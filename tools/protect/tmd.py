from __future__ import annotations

import argparse
from collections import OrderedDict
from pathlib import Path
from typing import Dict, List, Tuple

SECTION_HEADER = "[SECURE_ENGINE]"

BASELINE = "baseline"
ALL_ON = "all_on"
OPT_PREFIX = "opt__"
XB_PREFIX = "xb__"

PROTECTION_OPTIONS: "OrderedDict[str, List[Tuple[str, str]]]" = OrderedDict(
    [
        ("ANTIDEBUG", [("OPTION_PROTECTION_IS_ANTIDEBUG", "true")]),
        ("API_WRAPPER_ENABLED", [("OPTION_PROTECTION_IS_API_WRAPPER_ENABLED", "true")]),
        ("FILE_REGISTRY_MONITORS", [("OPTION_PROTECTION_IS_FILE_REGISTRY_MONITORS", "true")]),
        ("ENTRYPOINT_OBFUSCATION", [("OPTION_PROTECTION_IS_ENTRYPOINT_OBFUSCATION", "true")]),
        ("ANTIPATCHING", [("OPTION_PROTECTION_IS_ANTIPATCHING", "true")]),
        ("SANDBOX_MONITORS", [("OPTION_PROTECTION_IS_SANDBOX_MONITORS", "true")]),
        ("VMWARE_SUPPORT", [("OPTION_PROTECTION_IS_VMWARE_SUPPORT", "false")]),
        ("INTEGRITY_CHECKS", [("OPTION_MACROS_INTEGRITY_CHECKS", "true")]),
        (
            "COMPRESSION",
            [
                ("OPTION_COMPRESSION_COMPRESS_APPLICATION", "true"),
                ("OPTION_COMPRESSION_COMPRESS_RESOURCES", "true"),
                ("OPTION_COMPRESSION_COMPRESS_SECUREENGINE", "true"),
            ],
        ),
    ]
)

XBUNDLER_OPTIONS: "OrderedDict[str, List[str]]" = OrderedDict(
    [
        (
            "HOOK_GETPROFILE",
            [
                "OPTION_XBUNDLER_HOOK_FIND_NEXT_FILE",
                "OPTION_XBUNDLER_IS_SUPPORT_GETPRIVATEPROFILE",
            ],
        ),
        ("MAXIMIZE_SPEED", ["OPTION_XBUNDLER_MAXIMIZE_SPEED"]),
    ]
)

PROTECTION_KEY_ON_VALUE: Dict[str, str] = {
    key: on for pairs in PROTECTION_OPTIONS.values() for (key, on) in pairs
}

ALL_PROTECTION_KEYS: List[str] = list(PROTECTION_KEY_ON_VALUE.keys())
ALL_XBUNDLER_KEYS: List[str] = [
    key for keys in XBUNDLER_OPTIONS.values() for key in keys
]


def on_value(key: str) -> str:
    return PROTECTION_KEY_ON_VALUE[key]


def off_value(key: str) -> str:
    return "false" if PROTECTION_KEY_ON_VALUE[key] == "true" else "true"


def variant_names() -> List[str]:
    return [BASELINE] + [OPT_PREFIX + name for name in PROTECTION_OPTIONS] + [ALL_ON]


def bundled_variant_names() -> List[str]:
    return [BASELINE] + [XB_PREFIX + name for name in XBUNDLER_OPTIONS] + [ALL_ON]


def bundler_files() -> List[Tuple[str, str]]:
    return [
        (r"%INPUT_FILE_FOLDER%\mylib.dll", r"%APP_FOLDER%\mylib.dll"),
        (r"%INPUT_FILE_FOLDER%\data.bin", r"%APP_FOLDER%\data.bin"),
    ]


class TmdProject:
    def __init__(self, header: str, items: "OrderedDict[str, str]") -> None:
        self.header = header
        self._items: "OrderedDict[str, str]" = OrderedDict(items)

    @classmethod
    def parse(cls, text: str) -> "TmdProject":
        header = SECTION_HEADER
        items: "OrderedDict[str, str]" = OrderedDict()
        for raw in text.splitlines():
            line = raw.rstrip("\r")
            if not line.strip():
                continue
            if line.startswith("[") and line.endswith("]"):
                header = line
                continue
            if "=" in line:
                key, value = line.split("=", 1)
                items[key] = value
        return cls(header, items)

    @classmethod
    def load(cls, path) -> "TmdProject":
        text = Path(path).read_text(encoding="utf-8-sig")
        return cls.parse(text)

    def dumps(self) -> str:
        lines = [self.header]
        lines.extend(f"{key}={value}" for key, value in self._items.items())
        return "\r\n".join(lines) + "\r\n"

    def save(self, path) -> None:
        Path(path).write_text(self.dumps(), encoding="utf-8-sig", newline="")

    def get(self, key: str, default=None):
        return self._items.get(key, default)

    def set(self, key: str, value: str) -> None:
        self._items[key] = value

    def has(self, key: str) -> bool:
        return key in self._items

    def keys(self) -> List[str]:
        return list(self._items.keys())

    def as_dict(self) -> Dict[str, str]:
        return dict(self._items)

    def set_io(self, input_file, output_file) -> None:
        self.set("INPUT_FILE_NAME", str(input_file))
        self.set("OUTPUT_FILE_NAME", str(output_file))

    def _clear_bundler_entries(self) -> None:
        for key in [k for k in self._items if k.startswith("OPTION_XBUNDLER_FILE_")]:
            del self._items[key]

    def set_bundler(self, bundled: bool) -> None:
        self._clear_bundler_entries()
        for key in ALL_XBUNDLER_KEYS:
            self.set(key, "false")
        if not bundled:
            self.set("OPTION_XBUNDLER_IS_ENABLED", "false")
            self.set("OPTION_XBUNDLER_NUMBER_FILES", "0")
            return
        files = bundler_files()
        self.set("OPTION_XBUNDLER_IS_ENABLED", "true")
        self.set("OPTION_XBUNDLER_NUMBER_FILES", str(len(files)))
        for i, (src, vpath) in enumerate(files):
            self.set(f"OPTION_XBUNDLER_FILE_NAME_AT_{i}", src)
            self.set(f"OPTION_XBUNDLER_FILE_TYPE_AT_{i}", "EXTRACT_NEVER")
            self.set(f"OPTION_XBUNDLER_FILE_VIRTUAL_PATH_AT_{i}", vpath)

    def apply_variant(self, variant: str) -> None:
        for key in ALL_PROTECTION_KEYS:
            self.set(key, off_value(key))

        if variant == BASELINE:
            return
        if variant == ALL_ON:
            for key in ALL_PROTECTION_KEYS:
                self.set(key, on_value(key))
            return
        if variant.startswith(OPT_PREFIX):
            name = variant[len(OPT_PREFIX):]
            if name not in PROTECTION_OPTIONS:
                raise ValueError(f"unknown protection option: {name}")
            for key, on in PROTECTION_OPTIONS[name]:
                self.set(key, on)
            return
        if variant.startswith(XB_PREFIX):
            name = variant[len(XB_PREFIX):]
            if name not in XBUNDLER_OPTIONS:
                raise ValueError(f"unknown xbundler option: {name}")
            return
        raise ValueError(f"unknown variant: {variant}")

    def apply_xbundler_variant(self, variant: str) -> None:
        if variant == ALL_ON:
            for key in ALL_XBUNDLER_KEYS:
                self.set(key, "true")
            return
        if variant.startswith(XB_PREFIX):
            name = variant[len(XB_PREFIX):]
            if name not in XBUNDLER_OPTIONS:
                raise ValueError(f"unknown xbundler option: {name}")
            for key in XBUNDLER_OPTIONS[name]:
                self.set(key, "true")


def render(
    baseline_path,
    *,
    variant: str,
    input_file: str,
    output_file: str,
    bundled: bool,
) -> TmdProject:
    proj = TmdProject.load(baseline_path)
    proj.set_io(input_file, output_file)
    proj.apply_variant(variant)
    proj.set_bundler(bundled)
    if bundled:
        proj.apply_xbundler_variant(variant)
    return proj


def _main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--variant", required=True)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--bundled", action="store_true")
    args = parser.parse_args(argv)

    proj = render(
        args.baseline,
        variant=args.variant,
        input_file=args.input,
        output_file=args.output,
        bundled=args.bundled,
    )
    print(proj.dumps(), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
