# Distribution packaging

MenuOCR's Linux packages use the same upstream release tarball. It contains
only the original Linux implementation, app icon, and MIT license.
The checked packages currently target Debian/Ubuntu, Fedora, and Arch.
No package here implies inclusion in a distribution's official repositories.

- Debian: place the contents of `debian/` at the root of the extracted
  upstream tarball, naming the adjacent original tarball
  `menuocr_<version>.orig.tar.gz`. Build with `dpkg-buildpackage`.
- Fedora: build `rpm/menuocr.spec` with `rpmbuild` or `mock`. Put the upstream
  tarball in the sources directory. RHEL and EPEL compatibility is not tested.
- Arch: render `arch/PKGBUILD.in` with the release archive's SHA-256, then use
  `makepkg`. Regenerate `.SRCINFO` with `makepkg --printsrcinfo` after changes.
  AUR publication uses the maintainer's own AUR account and registered SSH key.
- Release CI runs the installed application checks on all three package types
  and keeps the packaged binaries separate from any official distro submission.
