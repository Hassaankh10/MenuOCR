# MenuOCR for Linux

The Linux version is a standalone Python/Tk desktop app. It uses Tesseract and ZBar locally; it does not need an account or an Internet connection after installation.

## Install

Download the package for your distro from the [Linux release](https://github.com/Hassaankh10/MenuOCR/releases/tag/linux-v1.0.1):

- Ubuntu/Debian: `sudo apt install ./menuocr_1.0.1-1_all.deb`
- Fedora 44: `sudo dnf install ./menuocr-1.0.1-1.fc44.noarch.rpm`
- Arch: extract `menuocr-aur-1.0.1.tar.gz` and run `makepkg -si` as a normal user.

These are direct downloads, not distro repository listings.

Open **MenuOCR** from your app menu, or run `menuocr` in a terminal.

- **X11:** Use **Capture region** or press **Ctrl+Shift+O** while the app is running, then drag a rectangle. Press **Esc** to cancel. You can minimize the app and keep using the shortcut. If another app already has the shortcut, use the button.
- **Wayland:** Capture with your desktop's screenshot tool, then use **Open image**. Global hotkeys and direct screen capture are X11-only in this release.
- Recognized text is copied as plain text and displayed in an editable box. If a QR code is detected, its contents take priority; MenuOCR never opens QR links.
- English is installed with the package. Install additional Tesseract language packs and enter their codes in **Language**, for example `eng+urd` if both English and Urdu are installed.
- On X11, keep MenuOCR open while pasting unless your desktop has a clipboard manager that retains copied text after an app closes.

For scripts, run `menuocr --text image.png` to print the result. To open a file in the app, use `menuocr --file image.png`.

The Linux version focuses on region and image OCR, QR decoding, and plain-text copying. It does not include the macOS/Windows tray UI or formatted clipboard output.

## Build and smoke-test

```sh
bash Linux/build.sh
sudo apt install ./dist/linux/menuocr_1.0.1_all.deb
sudo apt install xvfb xauth
xvfb-run -a python3 Linux/smoke.py "$(command -v menuocr)"
```
