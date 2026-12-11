from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, Optional

from . import tmd
from .matrix import Cell


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def flipped_keys(variant: str, bundled: bool = False) -> Dict[str, str]:
    keys: Dict[str, str] = {}
    if variant == tmd.ALL_ON:
        for pairs in tmd.PROTECTION_OPTIONS.values():
            for key, on in pairs:
                keys[key] = on
    elif variant.startswith(tmd.OPT_PREFIX):
        name = variant[len(tmd.OPT_PREFIX):]
        if name not in tmd.PROTECTION_OPTIONS:
            raise ValueError(f"unknown option: {name}")
        for key, on in tmd.PROTECTION_OPTIONS[name]:
            keys[key] = on
    if bundled:
        if variant == tmd.ALL_ON:
            keys.update({k: "true" for k in tmd.ALL_XBUNDLER_KEYS})
        elif variant.startswith(tmd.XB_PREFIX):
            name = variant[len(tmd.XB_PREFIX):]
            if name not in tmd.XBUNDLER_OPTIONS:
                raise ValueError(f"unknown xbundler option: {name}")
            keys.update({k: "true" for k in tmd.XBUNDLER_OPTIONS[name]})
    return keys


@dataclass
class ManifestEntry:
    output: str
    variant: str
    version: str
    arch: str
    bundler: str
    flipped_keys: Dict[str, str]
    tmd: str
    source_exe: str
    source_sha256: str
    output_sha256: Optional[str] = None


def make_entry(cell: Cell, source_exe: Path, output_file: Path) -> ManifestEntry:
    return ManifestEntry(
        output=cell.output_name,
        variant=cell.variant,
        version=cell.version,
        arch=cell.arch,
        bundler=cell.bundler,
        flipped_keys=flipped_keys(cell.variant, cell.bundled),
        tmd=cell.tmd_name,
        source_exe=str(source_exe),
        source_sha256=sha256_file(source_exe) if Path(source_exe).is_file() else "",
        output_sha256=sha256_file(output_file) if Path(output_file).is_file() else None,
    )


def write_manifest(directory: Path, entries: Dict[str, ManifestEntry]) -> Path:
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    payload = {name: asdict(entry) for name, entry in entries.items()}
    path = directory / "manifest.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path
