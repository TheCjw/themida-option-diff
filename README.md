# themida-samples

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
`XBUNDLER_OPTIONS`): `HOOK_GETPROFILE` (`HOOK_FIND_NEXT_FILE` +
`IS_SUPPORT_GETPRIVATEPROFILE` as one group) and `MAXIMIZE_SPEED`.

## Product matrix (~19)

Fine OFAT runs on a fixed base `3.2.4 / x64 / plain` (all 11 protection variants); the
version and arch axes are compared at `baseline` and `all_on` only, and the xbundler
axis (`3.2.4 / x64 / bundled`) runs `baseline`, the two xbundler-option variants, and
`all_on`. Output layout:
`out/<version>/<arch>/<bundler>/<variant>.exe`, with a `<variant>.tmd` snapshot and a
`manifest.json` (variant, flipped keys, version, arch, source/output hashes) per directory.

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
./run.ps1 -NoBuild --variant opt__ANTIDEBUG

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
