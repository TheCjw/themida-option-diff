from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, List


def build_command(protector: Path, tmd_path: Path) -> List[str]:
    return [str(protector), "/protect", str(tmd_path)]


@dataclass
class ProtectResult:
    returncode: int
    stdout: str
    stderr: str
    output_exists: bool
    command: List[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.returncode == 0 and self.output_exists


def run_protect(
    protector: Path,
    tmd_path: Path,
    output_file: Path,
    *,
    timeout: float = 600.0,
    runner: Callable = subprocess.run,
) -> ProtectResult:
    cmd = build_command(Path(protector), Path(tmd_path))
    proc = runner(cmd, capture_output=True, text=True, timeout=timeout)
    return ProtectResult(
        returncode=proc.returncode,
        stdout=proc.stdout or "",
        stderr=proc.stderr or "",
        output_exists=Path(output_file).is_file(),
        command=cmd,
    )
