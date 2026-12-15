#!/usr/bin/env bash
set -euo pipefail
dnf -y install rpm-build rpmdevtools desktop-file-utils python3-devel \
    xorg-x11-server-Xvfb xorg-x11-xauth dejavu-sans-fonts
mkdir -p /root/rpmbuild/{SOURCES,SPECS}
cp /dist/menuocr-1.0.1.tar.gz /root/rpmbuild/SOURCES/
cp /src/Linux/packaging/rpm/menuocr.spec /root/rpmbuild/SPECS/
rpmbuild -ba /root/rpmbuild/SPECS/menuocr.spec
rpmfile="$(find /root/rpmbuild/RPMS -name 'menuocr-*.noarch.rpm' -print -quit)"
test -n "$rpmfile"
dnf -y install "$rpmfile"
rpm -qf /usr/bin/menuocr
desktop-file-validate /usr/share/applications/menuocr.desktop
xvfb-run -a -s '-screen 0 1280x800x24' python3 /src/Linux/smoke.py /usr/bin/menuocr
cp "$rpmfile" /root/rpmbuild/SRPMS/*.src.rpm /dist/
