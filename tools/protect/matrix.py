from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

from . import tmd

PLAIN = "plain"
BUNDLED = "bundled"


@dataclass(frozen=True)
class Cell:
    version: str
    arch: str
    bundler: str
    variant: str

    @property
    def bundled(self) -> bool:
        return self.bundler == BUNDLED

    @property
    def output_name(self) -> str:
        return f"{self.variant}.exe"

    @property
    def tmd_name(self) -> str:
        return f"{self.variant}.tmd"

    def rel_dir(self) -> Path:
        return Path(self.version) / self.arch / self.bundler


@dataclass
class MatrixConfig:
    base_version: str = "3.2.4"
    base_arch: str = "x64"
    base_bundler: str = PLAIN
    axis_version: str = "3.1.8.0"
    axis_arch: str = "x86"
    axis_bundler: str = BUNDLED
    corr_variants: Tuple[str, ...] = ("baseline", "all_on")


def generate_cells(config: MatrixConfig | None = None) -> List[Cell]:
    config = config or MatrixConfig()
    cells: List[Cell] = []

    for variant in tmd.variant_names():
        cells.append(Cell(config.base_version, config.base_arch, config.base_bundler, variant))

    for variant in config.corr_variants:
        cells.append(Cell(config.axis_version, config.base_arch, config.base_bundler, variant))

    for variant in config.corr_variants:
        cells.append(Cell(config.base_version, config.axis_arch, config.base_bundler, variant))

    for variant in tmd.bundled_variant_names():
        cells.append(Cell(config.base_version, config.base_arch, config.axis_bundler, variant))

    return cells


def format_plan(cells: List[Cell], out_root: Path) -> str:
    lines = [f"{len(cells)} cells:"]
    for c in cells:
        dest = out_root / c.rel_dir() / c.output_name
        lines.append(f"  [{c.version} | {c.arch} | {c.bundler}] {c.variant:<28} -> {dest}")
    return "\n".join(lines)
