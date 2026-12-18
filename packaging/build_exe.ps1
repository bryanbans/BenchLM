# Builds BOTH standalone Windows executables (no Python required for end users):
#   1. dist\BenchLM.exe      — Windowed native desktop app (pywebview / Edge WebView2, zero terminal)
#   2. dist\benchlm-cli.exe  — Standalone terminal CLI (PowerShell / CMD)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Venv = Join-Path $Root ".build-venv"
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

Write-Output "Building standalone windowed Desktop App (dist\BenchLM.exe)..."
& $MakeSpec `
    --onefile `
    --windowed `
    --name "BenchLM" `
    --icon "benchlm\ui\benchlm.ico" `
    --add-data "build\sandbox_py;benchlm\sandbox_py" `
    --add-data "benchlm\fixtures;benchlm\fixtures" `
    --add-data "benchlm\benchmarks;benchlm\benchmarks" `
    --add-data "benchlm\manifest.json;benchlm" `
    --add-data "benchlm\ui\documents.js;benchlm\ui" `
    --add-data "benchlm\ui\memory.js;benchlm\ui" `
    --add-data "benchlm\ui\knowledge.js;benchlm\ui" `
    --add-data "benchlm\ui\workflows.js;benchlm\ui" `
    --add-data "benchlm\ui\setup.js;benchlm\ui" `
    --add-data "benchlm\ui\optimize.js;benchlm\ui" `
    --add-data "benchlm\ui\evidence.js;benchlm\ui" `
    --add-data "benchlm\ui\monitor.js;benchlm\ui" `
    --add-data "benchlm\ui\projects.html;benchlm\ui" `
    --add-data "benchlm\ui\index.html;benchlm\ui" `
    --add-data "benchlm\ui\logo.svg;benchlm\ui" `
    --collect-all "webview" `
    benchlm_desktop.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Py packaging\exclude_system_runtime.py "BenchLM.spec"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Py -m PyInstaller --noconfirm --clean "BenchLM.spec"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }


Write-Output "Building standalone Terminal CLI (dist\benchlm-cli.exe)..."
& $MakeSpec `
    --onefile `
    --console `
    --name "benchlm-cli" `
    --icon "benchlm\ui\benchlm.ico" `
    --add-data "build\sandbox_py;benchlm\sandbox_py" `
    --add-data "benchlm\fixtures;benchlm\fixtures" `
    --add-data "benchlm\benchmarks;benchlm\benchmarks" `
    --add-data "benchlm\manifest.json;benchlm" `
    --add-data "benchlm\ui\documents.js;benchlm\ui" `
    --add-data "benchlm\ui\memory.js;benchlm\ui" `
    --add-data "benchlm\ui\knowledge.js;benchlm\ui" `
    --add-data "benchlm\ui\workflows.js;benchlm\ui" `
    --add-data "benchlm\ui\setup.js;benchlm\ui" `
    --add-data "benchlm\ui\optimize.js;benchlm\ui" `
    --add-data "benchlm\ui\evidence.js;benchlm\ui" `
    --add-data "benchlm\ui\monitor.js;benchlm\ui" `
    --add-data "benchlm\ui\projects.html;benchlm\ui" `
    --add-data "benchlm\ui\index.html;benchlm\ui" `
    --add-data "benchlm\ui\logo.svg;benchlm\ui" `
    benchlm_cli_entry.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Py packaging\exclude_system_runtime.py "benchlm-cli.spec"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Py -m PyInstaller --noconfirm --clean "benchlm-cli.spec"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }


Write-Output ""
Write-Output "Build complete:"
Write-Output "  Desktop App:  $Root\dist\BenchLM.exe"
Write-Output "  Terminal CLI: $Root\dist\benchlm-cli.exe"
