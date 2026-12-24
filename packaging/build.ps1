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
# ICEHOUSE's roster tools go in as one zip; the launcher unpacks it on first use (icehouse/roster.py)
$helper = Join-Path $root 'helper\out'
if (-not (Test-Path (Join-Path $helper 'icehouse-engine.exe'))) { throw 'Run packaging\build_helper.ps1 first.' }
if (Get-ChildItem $helper -Recurse -Filter 'oo2core*') { throw 'Oodle is in helper\out. It must never be packed.' }
& $py packaging\zip_helper.py $helper build\helper.zip
if ($LASTEXITCODE -ne 0) { throw "could not pack the helper" }
& $py -m PyInstaller --noconfirm --clean --onefile --noconsole --name ICEHOUSE --add-data "$web;icehouse\web" `
    --add-data "$root\build\helper.zip;." --add-data "$root\build\helper.zip.sha256;." --version-file "$root\build\version.txt" `
    --paths $root --distpath dist --workpath build\pyinstaller --specpath build --log-level WARN packaging\icehouse_main.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }
& $py packaging\zip_release.py
if ($LASTEXITCODE -ne 0) { throw "could not make the release zip" }
