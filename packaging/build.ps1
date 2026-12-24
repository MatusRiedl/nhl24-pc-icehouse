# Build dist\ICEHOUSE.exe (one file, no console).
#   powershell -ExecutionPolicy Bypass -File packaging\build.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$py = Join-Path $root '.venv\Scripts\python.exe'
if (Get-Process -Name ICEHOUSE -ErrorAction SilentlyContinue) { throw "Close ICEHOUSE first." }
if (-not (Test-Path $py)) { python -m venv .venv }
& $py -m pip install --quiet --disable-pip-version-check "pywebview==6.2.1" pyinstaller pillow pytest
if ($LASTEXITCODE -ne 0) { throw "could not install the build tools" }
& $py -m pytest -q
if ($LASTEXITCODE -ne 0) { throw "tests failed" }
$web = Join-Path $root 'icehouse\web'
& $py -m PyInstaller --noconfirm --clean --onefile --noconsole --name ICEHOUSE --add-data "$web;icehouse\web" `
    --paths $root --distpath dist --workpath build --specpath build --log-level WARN packaging\icehouse_main.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }
Write-Host "Built $root\dist\ICEHOUSE.exe"
