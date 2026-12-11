from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

from . import check, manifest, matrix, tmd
from .matrix import Cell, MatrixConfig
from .registry import load_registry
from .runner import run_protect

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BASELINE = REPO_ROOT / "tmd" / "baseline.tmd"
DEFAULT_VERSIONS = REPO_ROOT / "versions.yaml"
DEFAULT_OUT = REPO_ROOT / "out"
DEFAULT_BUILD = REPO_ROOT / "build"


def source_dir(build_root: Path, arch: str) -> Path:
    return build_root / arch / "bin" / "Release"


def source_exe_name(bundled: bool) -> str:
    return "cli_xbundler.exe" if bundled else "cli.exe"


def required_sources(build_root: Path, arch: str, bundled: bool) -> List[Path]:
    d = source_dir(build_root, arch)
    if bundled:
        return [d / "cli_xbundler.exe", d / "mylib.dll", d / "data.bin"]
    return [d / "cli.exe"]


def parse_args(argv=None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="tools.protect")
    p.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    p.add_argument("--versions", type=Path, default=DEFAULT_VERSIONS)
    p.add_argument("--out", type=Path, default=DEFAULT_OUT)
    p.add_argument("--build-root", type=Path, default=DEFAULT_BUILD)
    p.add_argument("--timeout", type=float, default=600.0)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--variant", action="append", default=None)
    return p.parse_args(argv)


def select_cells(args: argparse.Namespace, versions: List[str]) -> List[Cell]:
    cells = matrix.generate_cells(versions)
    cfg = MatrixConfig()
    if args.smoke:
        cells = [
            c
            for c in cells
            if c.arch == cfg.base_arch
            and c.bundler == cfg.base_bundler
            and c.variant in ("baseline", "all_on")
        ]
    if args.variant:
        wanted = set(args.variant)
        cells = [c for c in cells if c.variant in wanted]
    return cells


def run(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

    args = parse_args(argv)
    registry = load_registry(args.versions)
    cells = select_cells(args, list(registry.keys()))

    if args.dry_run:
        print(matrix.format_plan(cells, args.out))
        return 0

    per_dir: "Dict[Path, Dict[str, manifest.ManifestEntry]]" = defaultdict(dict)
    reports: List[check.KeyCompatReport] = []
    failures: List[str] = []

    for cell in cells:
        version = registry.get(cell.version)
        if version is None:
            failures.append(f"version not in registry: {cell.version}")
            continue

        protector = version.protector(cell.arch)
        if not protector.is_file():
            failures.append(f"protector missing: {protector}")
            continue

        src_dir = source_dir(args.build_root, cell.arch)
        source_exe = src_dir / source_exe_name(cell.bundled)
        missing = [str(p) for p in required_sources(args.build_root, cell.arch, cell.bundled) if not p.is_file()]
        if missing:
            failures.append(f"build artifacts missing ({cell.arch}): {missing}")
            continue

        dest_dir = args.out / cell.rel_dir()
        dest_dir.mkdir(parents=True, exist_ok=True)
        output_file = dest_dir / cell.output_name
        tmd_path = dest_dir / cell.tmd_name

        proj = tmd.render(
            args.baseline,
            variant=cell.variant,
            input_file=str(source_exe),
            output_file=str(output_file),
            bundled=cell.bundled,
        )
        before = proj.as_dict()
        proj.save(tmd_path)

        print(f"[protect] {cell.version}/{cell.arch}/{cell.bundler}/{cell.variant} ...", flush=True)
        if output_file.exists():
            output_file.unlink()
        res = run_protect(protector, tmd_path, output_file, timeout=args.timeout)
        if not res.ok:
            failures.append(
                f"protect failed {cell.version}/{cell.arch}/{cell.bundler}/{cell.variant} "
                f"rc={res.returncode} out_exists={res.output_exists}"
            )
            if res.stderr:
                print("    stderr:", res.stderr.strip()[:300], file=sys.stderr)

        entry = manifest.make_entry(cell, source_exe, output_file)
        per_dir[dest_dir][cell.output_name] = entry

        reports.append(check.check_tmd_roundtrip(cell.version, before, tmd_path))

    for dest_dir, entries in per_dir.items():
        manifest.write_manifest(dest_dir, entries)
        print(f"[manifest] {dest_dir / 'manifest.json'} ({len(entries)})")

    print("\n=== key compatibility ===")
    bad = [r for r in reports if not r.ok]
    for r in reports:
        if not r.ok:
            print(" ", r.summary())
    print(f"checked: {len(reports) - len(bad)}/{len(reports)} OK, {len(bad)} incompatible")

    if failures:
        print("\n=== failures ===", file=sys.stderr)
        for f in failures:
            print("  -", f, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
