param([switch]$Live)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if ($Live) {
    python tests/rewrite_suite.py --live
} else {
    python tests/rewrite_suite.py
}

exit $LASTEXITCODE
