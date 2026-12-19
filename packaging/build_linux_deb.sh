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
VERSION="$("$PY" -c 'from vulcaris import __version__; print(__version__)')"
COMMON=(--noconfirm --clean --onedir
  --add-data 'vulcaris/manifest.json:vulcaris'
  --add-data 'vulcaris/fixtures:vulcaris/fixtures'
  --add-data 'vulcaris/benchmarks:vulcaris/benchmarks'
  --add-data 'vulcaris/ui:vulcaris/ui')
"$PY" -m PyInstaller "${COMMON[@]}" --name Vulcaris --collect-all webview \
  --hidden-import gi.repository.Gtk --hidden-import gi.repository.WebKit2 vulcaris_desktop.py
"$PY" -m PyInstaller "${COMMON[@]}" --name vulcaris-cli vulcaris_cli_entry.py

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
install -d "$STAGE/DEBIAN" "$STAGE/opt/vulcaris" "$STAGE/usr/bin" \
  "$STAGE/usr/share/applications" "$STAGE/usr/share/doc/vulcaris" \
  "$STAGE/usr/share/icons/hicolor/scalable/apps"
cp -a dist/Vulcaris dist/vulcaris-cli "$STAGE/opt/vulcaris/"
ln -s /opt/vulcaris/Vulcaris/Vulcaris "$STAGE/usr/bin/vulcaris-desktop"
ln -s /opt/vulcaris/vulcaris-cli/vulcaris-cli "$STAGE/usr/bin/vulcaris"
install -m 644 vulcaris/ui/logo.svg "$STAGE/usr/share/icons/hicolor/scalable/apps/vulcaris.svg"
install -m 644 LICENSE "$STAGE/usr/share/doc/vulcaris/copyright"
"$PY" packaging/collect_posix_licenses.py "$STAGE/usr/share/doc/vulcaris/licenses"
cat > "$STAGE/usr/share/applications/vulcaris.desktop" <<'EOF'
[Desktop Entry]
Name=Vulcaris
Comment=Local AI workbench
Exec=vulcaris-desktop
Icon=vulcaris
Type=Application
Categories=Utility;
Terminal=false
EOF
cat > "$STAGE/DEBIAN/control" <<EOF
Package: vulcaris
Version: $VERSION
Architecture: amd64
Maintainer: Vulcaris <252185257+bryanbans@users.noreply.github.com>
Depends: libc6 (>= 2.39), libstdc++6, libgomp1, libssl3t64, ca-certificates, gir1.2-gtk-3.0, gir1.2-webkit2-4.1, libvulkan1
Section: utils
Priority: optional
Description: Local AI workbench for chat, coding, and documents
 Includes the native desktop app and the vulcaris command-line tool.
EOF
PKG="Vulcaris-$VERSION-linux-amd64.deb"
dpkg-deb --root-owner-group --build "$STAGE" "dist/$PKG"
(cd dist && sha256sum "$PKG" > linux-SHA256SUMS.txt)
