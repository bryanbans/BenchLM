#!/usr/bin/env bash
# Builds standalone macOS BenchLM.app + BenchLM-macos.dmg AND standalone `benchlm` CLI binary.
# Run on macOS (Apple Silicon or Intel) with Python 3.10+.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

VENV="$ROOT/.build-venv-macos"
if [ ! -d "$VENV" ]; then
  python3 -m venv "$VENV"
fi
PY="$VENV/bin/python"

"$PY" -m pip install --quiet pyinstaller pywebview "pypdf>=6,<8" "Pillow>=10.1" "pypdfium2>=4,<6"

echo "Building macOS Desktop App (dist/BenchLM.app)..."
"$PY" -m PyInstaller \
  --noconfirm \
  --clean \
  --windowed \
  --name "BenchLM" \
  --osx-bundle-identifier "ai.benchlm.desktop" \
  --add-data "benchlm/manifest.json:benchlm" \
  --add-data "benchlm/fixtures:benchlm/fixtures" \
  --add-data "benchlm/ui/documents.js:benchlm/ui" \
  --add-data "benchlm/ui/index.html:benchlm/ui" \
  --add-data "benchlm/ui/logo.svg:benchlm/ui" \
  --collect-all "webview" \
  benchlm_desktop.py

echo "Building standalone macOS Terminal CLI (dist/benchlm)..."
"$PY" -m PyInstaller \
  --noconfirm \
  --clean \
  --onefile \
  --console \
  --name "benchlm" \
  --add-data "benchlm/manifest.json:benchlm" \
  --add-data "benchlm/fixtures:benchlm/fixtures" \
  --add-data "benchlm/ui/documents.js:benchlm/ui" \
  --add-data "benchlm/ui/index.html:benchlm/ui" \
  --add-data "benchlm/ui/logo.svg:benchlm/ui" \
  benchlm_cli_entry.py

echo "Packaging dist/BenchLM-macos.dmg..."
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
cp -R "$ROOT/dist/BenchLM.app" "$STAGE/BenchLM.app"
ln -s /Applications "$STAGE/Applications"
rm -f "$ROOT/dist/BenchLM-macos.dmg"
hdiutil create \
  -volname "BenchLM" \
  -srcfolder "$STAGE" \
  -ov \
  -format UDZO \
  "$ROOT/dist/BenchLM-macos.dmg"

echo "Build complete:"
echo "  macOS DMG:    $ROOT/dist/BenchLM-macos.dmg"
echo "  Terminal CLI: $ROOT/dist/benchlm"
