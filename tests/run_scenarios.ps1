$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

python tests/scenario_suite.py

exit $LASTEXITCODE
