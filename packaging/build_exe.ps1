# Builds BOTH standalone Windows executables (no Python required for end users):
#   1. dist\Vulcaris.exe      — Windowed native desktop app (pywebview / Edge WebView2, zero terminal)
#   2. dist\vulcaris-cli.exe  — Standalone terminal CLI (PowerShell / CMD)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Venv = Join-Path $Root ".build-venv"
if ($env:VULCARIS_BUILD_VENV) {
    $Venv = (Resolve-Path -LiteralPath $env:VULCARIS_BUILD_VENV).Path
}
$Py = Join-Path $Venv "Scripts\python.exe"
if (-not (Test-Path $Venv)) {
    # Only a new environment is populated. An existing one is the audited package set
    # (see package_windows_release.py), so it is checked and never upgraded here.
    # The exact audited packages, each checked against its pinned SHA-256.
    python -m venv $Venv
    & $Py -m pip install --quiet --no-deps --require-hashes -r packaging\windows-build.txt
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $Py -m pip install --quiet --no-deps --require-hashes --no-build-isolation -r packaging\windows-build-sdist.txt
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
& $Py -c "import importlib.metadata as m; [m.version(p) for p in ('pyinstaller', 'pywebview', 'pypdf', 'Pillow', 'pypdfium2')]"
if ($LASTEXITCODE -ne 0) { throw "The build environment is missing a dependency. Rebuild it from a new .build-venv." }

Write-Output "Preparing minimal embedded stdlib runtime for AppContainer coding sandbox..."
& $Py -c @"
import shutil, sys, zipfile
from pathlib import Path
base = Path(sys.base_prefix)
out = Path('build/sandbox_py')
out.mkdir(parents=True, exist_ok=True)
shutil.copy2(base / 'python.exe', out / 'python.exe')
ver_tag = f'python{sys.version_info.major}{sys.version_info.minor}'
lib = base / 'Lib'
skip = {'site-packages', 'test', 'tests', 'idlelib', 'tkinter', 'turtledemo', 'pydoc_data', 'ensurepip', 'venv', '__pycache__', 'ctypes', 'msilib', 'curses', 'sqlite3', 'dbm', 'xmlrpc'}
with zipfile.ZipFile(out / f'{ver_tag}.zip', 'w', zipfile.ZIP_DEFLATED) as zf:
    for p in lib.rglob('*.py'):
        rel = p.relative_to(lib)
        if rel.parts[0] in skip or '__pycache__' in rel.parts:
            continue
        zf.write(p, rel.as_posix())
"@
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$MakeSpec = Join-Path $Venv "Scripts\pyi-makespec.exe"

Write-Output "Building standalone windowed Desktop App (dist\Vulcaris.exe)..."
& $MakeSpec `
    --onefile `
    --windowed `
    --name "Vulcaris" `
    --icon "vulcaris\ui\vulcaris.ico" `
    --add-data "build\sandbox_py;vulcaris\sandbox_py" `
    --add-data "vulcaris\fixtures;vulcaris\fixtures" `
    --add-data "vulcaris\benchmarks;vulcaris\benchmarks" `
    --add-data "vulcaris\manifest.json;vulcaris" `
    --add-data "vulcaris\ui\preferences.js;vulcaris\ui" `
    --add-data "vulcaris\ui\documents.js;vulcaris\ui" `
    --add-data "vulcaris\ui\memory.js;vulcaris\ui" `
    --add-data "vulcaris\ui\knowledge.js;vulcaris\ui" `
    --add-data "vulcaris\ui\workflows.js;vulcaris\ui" `
    --add-data "vulcaris\ui\setup.js;vulcaris\ui" `
    --add-data "vulcaris\ui\optimize.js;vulcaris\ui" `
    --add-data "vulcaris\ui\evidence.js;vulcaris\ui" `
    --add-data "vulcaris\ui\monitor.js;vulcaris\ui" `
    --add-data "vulcaris\ui\projects.html;vulcaris\ui" `
    --add-data "vulcaris\ui\index.html;vulcaris\ui" `
    --add-data "vulcaris\ui\logo.svg;vulcaris\ui" `
    --collect-all "webview" `
    vulcaris_desktop.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Py packaging\exclude_system_runtime.py "Vulcaris.spec"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Py -m PyInstaller --noconfirm --clean "Vulcaris.spec"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }


Write-Output "Building standalone Terminal CLI (dist\vulcaris-cli.exe)..."
& $MakeSpec `
    --onefile `
    --console `
    --name "vulcaris-cli" `
    --icon "vulcaris\ui\vulcaris.ico" `
    --add-data "build\sandbox_py;vulcaris\sandbox_py" `
    --add-data "vulcaris\fixtures;vulcaris\fixtures" `
    --add-data "vulcaris\benchmarks;vulcaris\benchmarks" `
    --add-data "vulcaris\manifest.json;vulcaris" `
    --add-data "vulcaris\ui\preferences.js;vulcaris\ui" `
    --add-data "vulcaris\ui\documents.js;vulcaris\ui" `
    --add-data "vulcaris\ui\memory.js;vulcaris\ui" `
    --add-data "vulcaris\ui\knowledge.js;vulcaris\ui" `
    --add-data "vulcaris\ui\workflows.js;vulcaris\ui" `
    --add-data "vulcaris\ui\setup.js;vulcaris\ui" `
    --add-data "vulcaris\ui\optimize.js;vulcaris\ui" `
    --add-data "vulcaris\ui\evidence.js;vulcaris\ui" `
    --add-data "vulcaris\ui\monitor.js;vulcaris\ui" `
    --add-data "vulcaris\ui\projects.html;vulcaris\ui" `
    --add-data "vulcaris\ui\index.html;vulcaris\ui" `
    --add-data "vulcaris\ui\logo.svg;vulcaris\ui" `
    vulcaris_cli_entry.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Py packaging\exclude_system_runtime.py "vulcaris-cli.spec"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Py -m PyInstaller --noconfirm --clean "vulcaris-cli.spec"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }


Write-Output ""
Write-Output "Build complete:"
Write-Output "  Desktop App:  $Root\dist\Vulcaris.exe"
Write-Output "  Terminal CLI: $Root\dist\vulcaris-cli.exe"
