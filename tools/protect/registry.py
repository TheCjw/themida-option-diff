from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path

import yaml

ARCH_PROTECTOR = {
    "x86": "Themida.exe",
    "x64": "Themida64.exe",
}

ARCHES = tuple(ARCH_PROTECTOR.keys())


@dataclass(frozen=True)
class ThemidaVersion:
    label: str
    install_dir: Path

    def protector(self, arch: str) -> Path:
        try:
            exe = ARCH_PROTECTOR[arch]
        except KeyError:
            raise ValueError(f"unknown arch: {arch!r} (expected one of {ARCHES})")
        return self.install_dir / exe

    def protector_exists(self, arch: str) -> bool:
        return self.protector(arch).is_file()


def parse_registry(data: dict) -> "OrderedDict[str, ThemidaVersion]":
    versions: "OrderedDict[str, ThemidaVersion]" = OrderedDict()
    for entry in data.get("versions", []):
        label = str(entry["label"])
        install_dir = Path(str(entry["install_dir"]))
        versions[label] = ThemidaVersion(label=label, install_dir=install_dir)
    if not versions:
        raise ValueError("versions.yaml has no versions")
    return versions


def load_registry(path) -> "OrderedDict[str, ThemidaVersion]":
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return parse_registry(data)
