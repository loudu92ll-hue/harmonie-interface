param([switch]$Live)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if ($Live) {
    python tests/profile_simulation.py --live
} else {
    python tests/profile_simulation.py
}

exit $LASTEXITCODE
