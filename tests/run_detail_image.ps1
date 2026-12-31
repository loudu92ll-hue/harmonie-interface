$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
python tests/generate_detail_image.py
exit $LASTEXITCODE
