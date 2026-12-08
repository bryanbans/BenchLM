#!/usr/bin/env bash
# Build on Ubuntu 24.04 x86-64 with the distro's Python and WebKitGTK introspection packages.
set -euo pipefail
if [[ "$(uname -s)" != Linux || "$(uname -m)" != x86_64 ]]; then
  echo "Build this package on Ubuntu 24.04 x86-64." >&2
  exit 1
fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
VENV="$ROOT/.build-venv-linux"
if [[ ! -d "$VENV" ]]; then
  /usr/bin/python3 -m venv --system-site-packages "$VENV"
fi
PY="$VENV/bin/python"
"$PY" -c 'import gi; gi.require_version("WebKit2", "4.1"); from gi.repository import WebKit2'
"$PY" -m pip install --quiet pyinstaller pywebview "pypdf>=6,<8" "Pillow>=10.1" "pypdfium2>=4,<6"
VERSION="$("$PY" -c 'from benchlm import __version__; print(__version__)')"
COMMON=(--noconfirm --clean --onedir
  --add-data 'benchlm/manifest.json:benchlm'
  --add-data 'benchlm/fixtures:benchlm/fixtures'
  --add-data 'benchlm/benchmarks:benchlm/benchmarks'
  --add-data 'benchlm/ui:benchlm/ui')
"$PY" -m PyInstaller "${COMMON[@]}" --name BenchLM --collect-all webview \
  --hidden-import gi.repository.Gtk --hidden-import gi.repository.WebKit2 benchlm_desktop.py
"$PY" -m PyInstaller "${COMMON[@]}" --name benchlm-cli benchlm_cli_entry.py

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
install -d "$STAGE/DEBIAN" "$STAGE/opt/benchlm" "$STAGE/usr/bin" \
  "$STAGE/usr/share/applications" "$STAGE/usr/share/doc/benchlm" \
  "$STAGE/usr/share/icons/hicolor/scalable/apps"
cp -a dist/BenchLM dist/benchlm-cli "$STAGE/opt/benchlm/"
ln -s /opt/benchlm/BenchLM/BenchLM "$STAGE/usr/bin/benchlm-desktop"
ln -s /opt/benchlm/benchlm-cli/benchlm-cli "$STAGE/usr/bin/benchlm"
install -m 644 benchlm/ui/logo.svg "$STAGE/usr/share/icons/hicolor/scalable/apps/benchlm.svg"
install -m 644 LICENSE "$STAGE/usr/share/doc/benchlm/copyright"
"$PY" packaging/collect_posix_licenses.py "$STAGE/usr/share/doc/benchlm/licenses"
cat > "$STAGE/usr/share/applications/benchlm.desktop" <<'EOF'
[Desktop Entry]
Name=BenchLM
Comment=Local AI workbench
Exec=benchlm-desktop
Icon=benchlm
Type=Application
Categories=Utility;
Terminal=false
EOF
cat > "$STAGE/DEBIAN/control" <<EOF
Package: benchlm
Version: $VERSION
Architecture: amd64
Maintainer: BenchLM <252185257+bryanbans@users.noreply.github.com>
Depends: libc6 (>= 2.39), libstdc++6, libgomp1, libssl3t64, ca-certificates, gir1.2-gtk-3.0, gir1.2-webkit2-4.1, libvulkan1
Section: utils
Priority: optional
Description: Local AI workbench for chat, coding, and documents
 Includes the native desktop app and the benchlm command-line tool.
EOF
PKG="BenchLM-$VERSION-linux-amd64.deb"
dpkg-deb --root-owner-group --build "$STAGE" "dist/$PKG"
(cd dist && sha256sum "$PKG" > linux-SHA256SUMS.txt)
