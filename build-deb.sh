#!/bin/bash
# Build the Debian package from the files in the repository root.
# The program files are copied into triband-ui-deb/ here, so the root holds the only copy.
set -euo pipefail
cd "$(dirname "$0")"

PKG=triband-ui-deb
VERSION=$(sed -n 's/^Version: //p' "$PKG/DEBIAN/control")
OUT="triband-ui_${VERSION}_all.deb"

python3 -m py_compile triband_ui.py

install -D -m 644 triband_ui.py "$PKG/usr/share/triband-ui/triband_ui.py"
install -D -m 644 TribandUIMeter.control.js "$PKG/usr/share/triband-ui/bitwig/TribandUIMeter.control.js"
install -D -m 644 TribandFocus.control.js "$PKG/usr/share/triband-ui/bitwig/TribandFocus.control.js"

# Normalise permissions: directories 755, files 644, the launcher 755
find "$PKG" -type d -exec chmod 755 {} +
find "$PKG" -type f -exec chmod 644 {} +
chmod 755 "$PKG/usr/bin/triband-ui"

dpkg-deb --root-owner-group --build "$PKG" "$OUT"
echo "Built $OUT"
