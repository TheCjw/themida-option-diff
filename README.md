# themida-option-diff

A sample set for studying Themida v3 protection mechanisms by differential analysis.
Starting from an all-off baseline, it flips one protection option at a time (OFAT) plus
an all-on case, producing a batch of protected binaries whose PE differences can be
attributed to individual options. PE diffing itself is done manually (010 Editor,
x64dbg, etc.); this project only produces the protected binaries.

## Sample programs

The CLI performs a single deterministic run that exercises common Windows API groups
(`console, time, memory, module, snapshot, registry, file, crypto, winsock, seh`),
each wrapped with `OutputDebugStringA` markers. It never spawns a process, never writes
files, and shows no modal dialog. `--only <group>` isolates one group; `--list` lists them.

Two executables are built from the same sources, controlled by the `USE_MYLIB` macro:

- `cli.exe` (plain): fully self-contained, imports no `mylib.dll`, runs standalone.
- `cli_xbundler.exe` (xbundler): imports `mylib.dll` (visible in the import table) and
  reads `data.bin` through it. Both are bundled into the exe by Themida's xbundler, the
  feature that protects a key import-table DLL. Only xbundler study uses this binary.

## Protection variants

`baseline` + 8 boolean options + `COMPRESSION` + `all_on` (see `PROTECTION_OPTIONS` in
`tools/protect/tmd.py`). Speed/size trade-off and the code-virtualization VM are held
fixed across all variants.

When xbundler is enabled, two extra xbundler-only options are studied (see
`XBUNDLER_OPTIONS`): `xbundler_findnextfile_getprofile_on` (`HOOK_FIND_NEXT_FILE` +
`IS_SUPPORT_GETPRIVATEPROFILE` as one group) and `xbundler_maximize_speed_on`.

## Product matrix (19 per version)

Every version in `versions.yaml` gets the same full structure, so versions can be
compared like-for-like:

- `<version> / x64 / plain` - all 11 protection variants (fine OFAT)
- `<version> / x64 / bundled` - `baseline`, the two xbundler-option variants, and `all_on`
- `<version> / x86 / plain` - `baseline` and `all_on` (arch comparison)
- `<version> / x86 / bundled` - `baseline` and `all_on` (arch comparison, bundled)

That is 19 products per version (2 versions -> 38). Adding a version to `versions.yaml`
adds another full set. Output layout:
`out/<version>/<arch>/<bundler>/<variant>.exe`, with a `<variant>.tmd` snapshot and a
`manifest.json` (variant, flipped keys, version, arch, source/output hashes) per directory.

## Output reference

Each output's name encodes the protection it enables. `baseline` enables none (the
reference point); `all_on` enables every option in its column.

Protection variants (plain, `out/<version>/<arch>/plain/`):

| output | .tmd key(s) set | protection |
|---|---|---|
| `baseline.exe` | (none) | all protection off, reference |
| `antidebug_on.exe` | `OPTION_PROTECTION_IS_ANTIDEBUG=true` | anti-debugger detection |
| `api_wrapper_on.exe` | `OPTION_PROTECTION_IS_API_WRAPPER_ENABLED=true` | advanced API wrapping (hides/redirects imported APIs) |
| `file_registry_monitor_on.exe` | `OPTION_PROTECTION_IS_FILE_REGISTRY_MONITORS=true` | detect file/registry monitors (ProcMon, RegMon) |
| `entrypoint_obfuscation_on.exe` | `OPTION_PROTECTION_IS_ENTRYPOINT_OBFUSCATION=true` | obfuscate the original entry point |
| `antipatching_on.exe` | `OPTION_PROTECTION_IS_ANTIPATCHING=true` | anti-patching / anti-tampering of the file on disk |
| `sandbox_monitor_on.exe` | `OPTION_PROTECTION_IS_SANDBOX_MONITORS=true` | detect sandbox/monitoring environments |
| `vm_detection_on.exe` | `OPTION_PROTECTION_IS_VMWARE_SUPPORT=false` | **inverted key**: `false` enables VM detection (blocks virtual machines), `true` (baseline) allows running on a VM. This variant sets it `false`, so the exe refuses to run under a VM |
| `integrity_checks_on.exe` | `OPTION_MACROS_INTEGRITY_CHECKS=true` | runtime code integrity (CRC) checks |
| `compression_on.exe` | `OPTION_COMPRESSION_COMPRESS_APPLICATION` + `_RESOURCES` + `_SECUREENGINE` = `true` | compress application, resources and SecureEngine |
| `all_on.exe` | all of the above | every protection option on |

xbundler variants (bundled, `out/<version>/<arch>/bundled/`, xbundler always enabled):

| output | .tmd key(s) set true | xbundler behavior |
|---|---|---|
| `baseline.exe` | (none) | bundle `mylib.dll` + `data.bin`, all xbundler options off |
| `xbundler_findnextfile_getprofile_on.exe` | `OPTION_XBUNDLER_HOOK_FIND_NEXT_FILE` + `OPTION_XBUNDLER_IS_SUPPORT_GETPRIVATEPROFILE` | hook `FindNextFile` and support `GetPrivateProfileString` over bundled files |
| `xbundler_maximize_speed_on.exe` | `OPTION_XBUNDLER_MAXIMIZE_SPEED` | maximize xbundler extraction/access speed |
| `all_on.exe` | all protection options + all xbundler options | everything on |

Fixed in every variant (never flipped): `OPTION_PROTECTION_IS_SPEED_OVER_PROTECTION=true`,
`OPTION_PROTECTION_IS_SIZE_OVER_PROTECTION=false`,
`OPTION_PROTECTION_IS_OPTIMIZE_WINDOWS_ARM=true`, and the code-virtualization VM block.

## Usage

Prerequisites: [uv](https://docs.astral.sh/uv/), CMake, Visual Studio 2022, and two
Themida v3 installs (each containing `Themida.exe` and `Themida64.exe`). uv manages
Python and the dependencies (pyyaml, pytest). Copy `versions.example.yaml` to
`versions.yaml` and set each `install_dir`; `versions.yaml` holds machine-specific
paths and is git-ignored.

```powershell
uv sync                   # create the environment from pyproject.toml / uv.lock

./run.ps1                 # build x64 + x86, then run the full matrix
./run.ps1 --dry-run       # print the plan only
./run.ps1 --smoke         # fixed base baseline + all_on only
./run.ps1 -NoBuild --variant antidebug_on

uv run pytest             # unit tests
uv run python -m tools.protect --dry-run
```

## Layout

```
cli/        CLI sources (main.cpp, cli_core.{h,cpp})
mylib/      mylib.dll, the import-table DLL used only by cli_xbundler
assets/     data.bin
tmd/        baseline.tmd (protection-only, all off)
tools/protect/   batch protection tool (tmd, registry, runner, matrix, manifest, check)
versions.example.yaml  template Themida version registry (copy to versions.yaml)
tests/      pytest suite
pyproject.toml   uv project (deps, pytest config); uv.lock pins versions
```
