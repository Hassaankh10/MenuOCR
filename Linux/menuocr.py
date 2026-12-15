#!/usr/bin/python3
"""MenuOCR for Linux: local OCR and QR recognition."""
from __future__ import annotations

import argparse
import concurrent.futures
import io
import os
import re
import shutil
import subprocess
import sys
import tkinter as tk
from dataclasses import dataclass
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageGrab, ImageTk

Image.MAX_IMAGE_PIXELS = 45_000_000
LANG_PATTERN = re.compile(r"[a-zA-Z0-9_]+(?:\+[a-zA-Z0-9_]+)*\Z")


@dataclass(frozen=True)
class Result:
    kind: str
    text: str


def process(command: list[str], data: bytes) -> subprocess.CompletedProcess:
    return subprocess.run(command, input=data, capture_output=True, timeout=30, check=False)


def recognize(image: Image.Image, language: str = "eng") -> Result:
    if not LANG_PATTERN.fullmatch(language):
        raise ValueError("Use Tesseract language codes such as eng or eng+urd.")
    image = image.convert("RGB")
    buf = io.BytesIO()
    image.save(buf, "PNG")
    png = buf.getvalue()

    if shutil.which("zbarimg"):
        q = process(["zbarimg", "--quiet", "--xml", "-Sdisable", "-Sqrcode.enable", "-"], png)
        if q.returncode == 0:
            import base64
            import xml.etree.ElementTree as ET
            codes = []
            for node in ET.fromstring(q.stdout).iter():
                if node.tag.rsplit("}", 1)[-1] == "data" and node.text:
                    code = node.text
                    if node.get("format") == "base64":
                        code = base64.b64decode(code).decode("utf-8", errors="replace")
                    if code and code not in codes:
                        codes.append(code)
            if codes:
                return Result("QR", "\n".join(codes))

    output = process(["tesseract", "stdin", "stdout", "-l", language, "--psm", "6"], png)
    if output.returncode != 0:
        raise RuntimeError(output.stderr.decode("utf-8", errors="replace").strip() or "Tesseract could not read the image.")
    return Result("Text", output.stdout.decode("utf-8", errors="replace").strip())


def read_image(path: str) -> Image.Image:
    with Image.open(path) as source:
        if source.width * source.height > 45_000_000:
            raise ValueError("Images must be no larger than 45 megapixels.")
        return source.convert("RGB")


def is_x11() -> bool:
    return bool(os.environ.get("DISPLAY")) and not (
        os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland" or os.environ.get("WAYLAND_DISPLAY")
    )


def region(a: tuple[int, int], b: tuple[int, int], width: int, height: int):
    x0, x1 = sorted((max(0, min(width, a[0])), max(0, min(width, b[0]))))
    y0, y1 = sorted((max(0, min(height, a[1])), max(0, min(height, b[1]))))
    return (x0, y0, x1, y1) if x1 - x0 >= 5 and y1 - y0 >= 5 else None


class Hotkey:
    def __init__(self, master: tk.Tk, action):
        from Xlib import X, XK, display, error
        self.connection = display.Display()
        self.master = master
        try:
            conn = self.connection
            key = conn.keysym_to_keycode(XK.string_to_keysym("o"))
            if not key:
                raise RuntimeError("The current keyboard layout does not expose the O key.")
            modifier = X.ControlMask | X.ShiftMask
            # Discover the modifiers actually used by lock keys on this display.
            locking = {conn.keysym_to_keycode(XK.string_to_keysym(name))
                       for name in ("Caps_Lock", "Num_Lock", "Scroll_Lock")} - {0}
            variants = {modifier}
            for index, keys in enumerate(conn.get_modifier_mapping()):
                if locking.intersection(keys):
                    variants |= {mask | 1 << index for mask in variants}
            root = conn.screen().root
            traps = [error.CatchError(error.BadAccess) for _ in variants]
            for mask, trap in zip(sorted(variants), traps):
                root.grab_key(key, mask, False, X.GrabModeAsync, X.GrabModeAsync, onerror=trap)
            conn.sync()
            if any(trap.get_error() for trap in traps):
                raise RuntimeError("Ctrl+Shift+O is already assigned. Use the Capture region button instead.")

            def handle(_fd, _mask):
                while conn.pending_events():
                    ev = conn.next_event()
                    if ev.type == X.KeyPress and ev.detail == key:
                        action()

            master.createfilehandler(conn.fileno(), tk.READABLE, handle)
        except Exception:
            self.connection.close()
            raise

    def close(self):
        self.master.deletefilehandler(self.connection.fileno())
        self.connection.close()


class App:
    def __init__(self, root: tk.Tk, language: str):
        self.root = root
        self.language = tk.StringVar(value=language)
        self.status = tk.StringVar(value="Select an image to read its text or QR code offline.")
        self.worker = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        self.busy = False
        self.capturing = False
        self.overlay = None
        self.hotkey = None
        self.x11 = is_x11()
        root.title("MenuOCR")
        root.geometry("590x370")
        root.minsize(500, 330)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<Control-Shift-O>", lambda _e: self.capture())
        frame = ttk.Frame(root, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="MenuOCR", font=("Sans", 20, "bold")).pack(anchor="w")
        ttk.Label(frame, textvariable=self.status, wraplength=530).pack(anchor="w", pady=(3, 13))
        controls = ttk.Frame(frame)
        controls.pack(fill="x")
        self.capture_button = ttk.Button(controls, text="Capture region", command=self.capture)
        self.capture_button.pack(side="left")
        if not self.x11:
            self.capture_button.state(["disabled"])
        ttk.Button(controls, text="Open image…", command=self.choose).pack(side="left", padx=6)
        ttk.Button(controls, text="Copy result", command=self.copy).pack(side="left")
        ttk.Entry(controls, width=11, textvariable=self.language).pack(side="right")
        ttk.Label(controls, text="Language").pack(side="right", padx=6)
        self.result = tk.Text(frame, height=7, wrap="word", takefocus=True,
                              padx=10, pady=10, font=("Sans", 12), undo=True)
        self.result.pack(fill="both", expand=True, pady=(12, 0))
        ttk.Button(frame, text="Minimize", command=root.iconify).pack(anchor="e", pady=(10, 0))
        if self.x11:
            try:
                self.hotkey = Hotkey(root, self.capture)
                self.status.set("Ctrl+Shift+O captures a region, even when minimized.")
            except Exception as error:
                self.status.set("Global shortcut unavailable. Use Capture region.")
                print(f"MenuOCR: {error}", file=sys.stderr)
        else:
            self.status.set("Wayland: use your desktop’s screenshot tool, then open the image here.")

    def close(self):
        if self.hotkey:
            self.hotkey.close()
        self.worker.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()

    def choose(self):
        if self.busy or self.capturing:
            return
        path = filedialog.askopenfilename(title="Open an image",
                                          filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff"), ("All files", "*")])
        if path:
            self.analyze(lambda: read_image(path))

    def copy(self, text: str | None = None):
        text = self.result.get("1.0", "end-1c") if text is None else text
        if text:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)

    def capture(self):
        if not self.x11 or self.capturing or self.busy:
            return
        self.capturing = True
        self.root.withdraw()
        self.root.after(200, self.show_selection)

    def show_selection(self):
        try:
            screenshot = ImageGrab.grab(xdisplay=os.environ["DISPLAY"])
        except Exception as error:
            self.capturing = False
            self.root.deiconify()
            self.status.set(f"Could not capture the X11 screen: {error}")
            return
        window = self.overlay = tk.Toplevel(self.root)
        window.configure(bg="#111827")
        window.geometry(f"{screenshot.width}x{screenshot.height}+0+0")
        window.overrideredirect(True)
        window.attributes("-topmost", True)
        canvas = tk.Canvas(window, cursor="crosshair", highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        window.image = ImageTk.PhotoImage(screenshot)
        canvas.create_image(0, 0, image=window.image, anchor="nw")
        canvas.create_rectangle(12, 12, 365, 47, fill="#171b2d", outline="")
        hint = canvas.create_text(23, 29, text="Drag to select   •   Esc to cancel", fill="white", anchor="w", font=("Sans", 12))
        start = None
        rectangle = canvas.create_rectangle(0, 0, 0, 0, outline="#34d399", width=3, state="hidden")

        def finish(box=None):
            if self.overlay is None:
                return
            self.overlay = None
            self.capturing = False
            window.destroy()
            self.root.deiconify()
            if box:
                self.analyze(lambda: screenshot.crop(box))

        def press(event):
            nonlocal start
            start = (event.x, event.y)
            canvas.itemconfigure(rectangle, state="normal")
            canvas.coords(rectangle, *start, *start)

        def move(event):
            if start:
                canvas.coords(rectangle, *start, event.x, event.y)

        def release(event):
            if start:
                finish(region(start, (event.x, event.y), screenshot.width, screenshot.height))

        canvas.bind("<ButtonPress-1>", press); canvas.bind("<B1-Motion>", move); canvas.bind("<ButtonRelease-1>", release)
        window.bind("<Escape>", lambda _e: finish())
        window.bind("<ButtonPress-3>", lambda _e: finish())
        def activate():
            if self.overlay is not window:
                return
            if not window.winfo_viewable():
                window.after(20, activate)
                return
            window.grab_set()
            canvas.focus_force()
            # Override-redirect windows do not get focus from the window manager.
            from Xlib import X, display
            connection = display.Display()
            try:
                target = connection.create_resource_object("window", canvas.winfo_id())
                target.set_input_focus(X.RevertToParent, X.CurrentTime)
                connection.sync()
            finally:
                connection.close()

        window.after_idle(activate)

    def analyze(self, source):
        if self.busy:
            return
        language = self.language.get().strip()
        self.busy = True
        self.status.set("Reading locally…")
        future = self.worker.submit(lambda: recognize(source(), language))

        def poll():
            if not future.done():
                self.root.after(40, poll)
                return
            self.busy = False
            try:
                result = future.result()
            except Exception as error:
                self.status.set(f"Could not read the image: {error}")
                return
            if not result.text:
                self.status.set("No text or QR code found. The clipboard was left unchanged.")
                return
            self.result.delete("1.0", "end")
            self.result.insert("1.0", result.text)
            self.copy(result.text)
            self.status.set(f"{result.kind} copied to the clipboard.")

        self.root.after(40, poll)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", help="Open this image in the app")
    parser.add_argument("--text", metavar="IMAGE", help="Print OCR or QR text without opening a window")
    parser.add_argument("--language", default="eng", help="Tesseract language code (default: eng)")
    args = parser.parse_args()
    try:
        if args.text:
            result = recognize(read_image(args.text), args.language)
            if result.text:
                print(result.text)
            return 0 if result.text else 1
        root = tk.Tk(className="MenuOCR")
        app = App(root, args.language)
        if args.file:
            root.after(50, lambda: app.analyze(lambda: read_image(args.file)))
        root.mainloop()
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, tk.TclError) as error:
        print(f"MenuOCR: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
