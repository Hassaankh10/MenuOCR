#!/usr/bin/env bash
set -euo pipefail
pacman -Syu --noconfirm --needed python tk python-pillow python-xlib tesseract \
    tesseract-data-eng zbar desktop-file-utils xorg-server-xvfb xorg-xauth ttf-dejavu
useradd -m packager
cd /home/packager
cp /dist/menuocr-1.0.1.tar.gz .
sum="$(sha256sum menuocr-1.0.1.tar.gz | cut -d' ' -f1)"
sed "s/@SHA256@/$sum/" /src/Linux/packaging/arch/PKGBUILD.in > PKGBUILD
chown packager:packager PKGBUILD menuocr-1.0.1.tar.gz
runuser -u packager -- makepkg --printsrcinfo > .SRCINFO
runuser -u packager -- makepkg --noconfirm
pacman -U --noconfirm ./menuocr-*.pkg.tar.zst
pacman -Qo /usr/bin/menuocr
desktop-file-validate /usr/share/applications/menuocr.desktop
xvfb-run -a -s '-screen 0 1280x800x24' python /src/Linux/smoke.py /usr/bin/menuocr
tar -czf /dist/menuocr-aur-1.0.1.tar.gz PKGBUILD .SRCINFO
