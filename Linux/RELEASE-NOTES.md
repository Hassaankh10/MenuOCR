MenuOCR recognizes text and reads QR codes from screenshots without sending
images off the device.

- Ubuntu/Debian: install the downloaded package with
  `sudo apt install ./menuocr_1.0.1-1_all.deb`.
- Fedora: install the downloaded package with
  `sudo dnf install ./menuocr-1.0.1-1.fc44.noarch.rpm`.
- Arch: the release's AUR submission bundle contains the PKGBUILD and
  generated .SRCINFO. Extract it and use `makepkg -si` as your normal user.
- X11 supports the global Ctrl+Shift+O shortcut for selecting a screen region.
  On Wayland, open a screenshot taken with your desktop's screenshot tool.
- The MenuOCR implementation and shared icon are now MIT-licensed.
  Third-party dependencies retain their own licenses.

These are upstream GitHub release files, not official distro repo listings.
