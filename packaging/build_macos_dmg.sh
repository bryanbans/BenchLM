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
VERSION="$("$PY" -c 'from vulcaris import __version__; print(__version__)')"
DMG="Vulcaris-$VERSION-macos-arm64.dmg"
COMMON=(--noconfirm --clean --target-arch arm64
  --add-data 'vulcaris/manifest.json:vulcaris'
  --add-data 'vulcaris/fixtures:vulcaris/fixtures'
  --add-data 'vulcaris/benchmarks:vulcaris/benchmarks'
  --add-data 'vulcaris/ui:vulcaris/ui')
"$PY" -m PyInstaller "${COMMON[@]}" --windowed --name Vulcaris \
  --osx-bundle-identifier ai.vulcaris.desktop --collect-all webview vulcaris_desktop.py
"$PY" -m PyInstaller "${COMMON[@]}" --onefile --console --name vulcaris vulcaris_cli_entry.py

test "$(lipo -archs dist/Vulcaris.app/Contents/MacOS/Vulcaris)" = arm64
test "$(lipo -archs dist/vulcaris)" = arm64
codesign --verify --deep --strict dist/Vulcaris.app
dist/vulcaris --version
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
ditto dist/Vulcaris.app "$STAGE/Vulcaris.app"
cp dist/vulcaris LICENSE "$STAGE/"
"$PY" packaging/collect_posix_licenses.py "$STAGE/licenses"
ln -s /Applications "$STAGE/Applications"
hdiutil create -volname Vulcaris -srcfolder "$STAGE" -ov -format UDZO "dist/$DMG"
hdiutil verify "dist/$DMG"
(cd dist && shasum -a 256 "$DMG" > macos-SHA256SUMS.txt)
