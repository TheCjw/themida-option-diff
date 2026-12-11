from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

from .tmd import TmdProject


@dataclass
class KeyCompatReport:
    version: str
    tmd_path: str
    missing: List[str] = field(default_factory=list)
    added: List[str] = field(default_factory=list)
    changed: List[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.missing and not self.changed

    def summary(self) -> str:
        if self.ok:
            extra = f"(+{len(self.added)} default keys)" if self.added else ""
            return f"[{self.version}] OK {Path(self.tmd_path).name} {extra}".rstrip()
        parts = []
        if self.missing:
            parts.append(f"missing={self.missing}")
        if self.changed:
            parts.append(f"changed={self.changed}")
        return f"[{self.version}] INCOMPATIBLE {Path(self.tmd_path).name}: {'; '.join(parts)}"


def check_tmd_roundtrip(version: str, before: Dict[str, str], tmd_path) -> KeyCompatReport:
    after = TmdProject.load(tmd_path).as_dict()
    missing = [k for k in before if k not in after]
    added = [k for k in after if k not in before]
    changed = [k for k in before if k in after and after[k] != before[k]]
    return KeyCompatReport(version, str(tmd_path), missing, added, changed)
