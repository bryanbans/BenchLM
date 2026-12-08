#!/usr/bin/env bash
# Build and verify a DMG using native Apple Silicon Python.
set -euo pipefail
if [[ "$(uname -s)" != Darwin || "$(uname -m)" != arm64 ]]; then
  echo "Build this DMG on macOS with a native arm64 shell." >&2
  exit 1
fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
VENV="$ROOT/.build-venv-macos"
if [[ ! -d "$VENV" ]]; then
  python3 -m venv "$VENV"
fi
PY="$VENV/bin/python"
"$PY" -c 'import platform; assert platform.machine() == "arm64", "Use a native arm64 Python"'
"$PY" -m pip install --quiet pyinstaller pywebview "pypdf>=6,<8" "Pillow>=10.1" "pypdfium2>=4,<6"
VERSION="$("$PY" -c 'from benchlm import __version__; print(__version__)')"
DMG="BenchLM-$VERSION-macos-arm64.dmg"
COMMON=(--noconfirm --clean --target-arch arm64
  --add-data 'benchlm/manifest.json:benchlm'
  --add-data 'benchlm/fixtures:benchlm/fixtures'
  --add-data 'benchlm/benchmarks:benchlm/benchmarks'
  --add-data 'benchlm/ui:benchlm/ui')
"$PY" -m PyInstaller "${COMMON[@]}" --windowed --name BenchLM \
  --osx-bundle-identifier ai.benchlm.desktop --collect-all webview benchlm_desktop.py
"$PY" -m PyInstaller "${COMMON[@]}" --onefile --console --name benchlm benchlm_cli_entry.py

test "$(lipo -archs dist/BenchLM.app/Contents/MacOS/BenchLM)" = arm64
test "$(lipo -archs dist/benchlm)" = arm64
codesign --verify --deep --strict dist/BenchLM.app
dist/benchlm --version
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
ditto dist/BenchLM.app "$STAGE/BenchLM.app"
cp dist/benchlm LICENSE "$STAGE/"
"$PY" packaging/collect_posix_licenses.py "$STAGE/licenses"
ln -s /Applications "$STAGE/Applications"
hdiutil create -volname BenchLM -srcfolder "$STAGE" -ov -format UDZO "dist/$DMG"
hdiutil verify "dist/$DMG"
(cd dist && shasum -a 256 "$DMG" > macos-SHA256SUMS.txt)
