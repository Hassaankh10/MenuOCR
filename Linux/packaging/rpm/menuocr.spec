Name:           menuocr
Version:        1.0.1
Release:        1%{?dist}
Summary:        Offline screenshot OCR and QR reader
License:        MIT
URL:            https://github.com/Hassaankh10/MenuOCR
Source0:        %{url}/releases/download/linux-v%{version}/%{name}-%{version}.tar.gz
BuildArch:      noarch
BuildRequires:  desktop-file-utils
BuildRequires:  python3-devel
Requires:       python3-tkinter
Requires:       python3-pillow
Requires:       python3-pillow-tk
Requires:       python3-xlib
Requires:       tesseract
Requires:       tesseract-langpack-eng
Requires:       /usr/bin/zbarimg

%description
MenuOCR extracts text and QR codes from images locally. Select a screen
region on X11 or open a screenshot file on either X11 or Wayland.

%prep
%autosetup -n menuocr-%{version}

%build

%install
install -Dm755 Linux/menuocr.py %{buildroot}%{_bindir}/menuocr
desktop-file-install --dir=%{buildroot}%{_datadir}/applications Linux/menuocr.desktop
install -Dm644 Assets/AppIcon.png %{buildroot}%{_datadir}/icons/hicolor/1024x1024/apps/menuocr.png

%check
%{python3} -c 'import ast, pathlib; ast.parse(pathlib.Path("Linux/menuocr.py").read_text())'
desktop-file-validate Linux/menuocr.desktop

%files
%license LICENSE
%doc Linux/README.md
%{_bindir}/menuocr
%{_datadir}/applications/menuocr.desktop
%{_datadir}/icons/hicolor/1024x1024/apps/menuocr.png

%changelog
* Tue Dec 15 2026 Muhammad Hassaan <m.hassaan10.mh10@gmail.com> - 1.0.1-1
- Initial RPM packaging.
