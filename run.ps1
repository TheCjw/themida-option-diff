param(
    [switch]$NoBuild,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ProtectArgs
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

if (-not $NoBuild) {
    cmake --preset x64
    cmake --build --preset x64-release
    cmake --preset x86
    cmake --build --preset x86-release
}

Push-Location $root
try {
    uv run python -m tools.protect @ProtectArgs
} finally {
    Pop-Location
}
