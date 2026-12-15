#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
out="${1:-$root/dist/linux}"
version=1.0.1
mkdir -p -- "$out"
stage="$(mktemp -d)"
trap 'rm -rf -- "$stage"' EXIT
install -Dm755 "$root/Linux/menuocr.py" "$stage/usr/bin/menuocr"
install -Dm644 "$root/Linux/menuocr.desktop" "$stage/usr/share/applications/menuocr.desktop"
install -Dm644 "$root/Linux/README.md" "$stage/usr/share/doc/menuocr/README.md"
install -Dm644 "$root/Linux/packaging/debian/copyright" "$stage/usr/share/doc/menuocr/copyright"
install -Dm644 "$root/Assets/AppIcon.png" "$stage/usr/share/icons/hicolor/1024x1024/apps/menuocr.png"
mkdir -p "$stage/DEBIAN"
cat > "$stage/DEBIAN/control" <<EOF
Package: menuocr
Version: $version
Section: utils
Priority: optional
Architecture: all
Maintainer: Muhammad Hassaan <m.hassaan10.mh10@gmail.com>
Depends: python3 (>= 3.10), python3-tk, python3-pil, python3-pil.imagetk, python3-xlib, tesseract-ocr, tesseract-ocr-eng, zbar-tools
Homepage: https://github.com/Hassaankh10/MenuOCR
Description: Local screenshot OCR and QR reader
 Copy text from a selected screen region on X11, or open an image file.
 All OCR and QR recognition runs locally.
EOF
dpkg-deb --root-owner-group --build "$stage" "$out/menuocr_${version}_all.deb"
(cd -- "$out" && sha256sum "menuocr_${version}_all.deb" > SHA256SUMS)
