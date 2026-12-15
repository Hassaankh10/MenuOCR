#!/usr/bin/env python3
"""Exercise the installed entry point and X11 capture on an isolated display."""
from __future__ import annotations
import os
import subprocess
import sys
import tempfile
import time
import tkinter as tk
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from Xlib import X, XK, display, error
from Xlib.ext import xtest

cli = sys.argv[1]
fixtures = Path(__file__).resolve().parents[1] / "Tests" / "Fixtures"
env = dict(os.environ, XDG_SESSION_TYPE="x11")
env.pop("WAYLAND_DISPLAY", None)


def until(action, timeout=10):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        root.update()
        if action():
            return
        time.sleep(.04)
    raise AssertionError("Timed out waiting for MenuOCR")


with tempfile.TemporaryDirectory() as directory:
    file = Path(directory) / "sample.png"
    font = ImageFont.truetype("DejaVuSans.ttf", 44)
    target = Image.new("RGB", (680, 180), "white")
    ImageDraw.Draw(target).text((14, 42), "MenuOCR Linux smoke test", font=font, fill="black")
    target.save(file)
    output = subprocess.check_output([cli, "--text", str(file)], text=True, env=env).strip()
    assert output == "MenuOCR Linux smoke test", repr(output)
    code = subprocess.check_output([cli, "--text", str(fixtures / "qr-url.png")], text=True, env=env).strip()
    assert code.startswith("https://"), repr(code)
    empty = subprocess.run([cli, "--text", str(fixtures / "qr-blank.png")], capture_output=True, env=env)
    assert empty.returncode == 1 and empty.stdout == b"", (empty.returncode, empty.stdout)

root = tk.Tk()
root.title("OCR target")
root.geometry("680x180+40+485")
tk.Label(root, text="MenuOCR Linux screen test", background="white",
         font=("DejaVu Sans", 34)).pack(fill="both", expand=True)
root.update()
conn = display.Display()
screen = conn.screen().root
app = subprocess.Popen([cli], env=env)

def keys(bits):
    for key, pressed in bits:
        xtest.fake_input(conn, X.KeyPress if pressed else X.KeyRelease,
                         conn.keysym_to_keycode(XK.string_to_keysym(key)))
    conn.sync()


def title(w):
    try:
        return w.get_wm_name() or ""
    except Exception:
        return ""


def overlay():
    windows = []
    for candidate in screen.query_tree().children:
        try:
            attrs = candidate.get_attributes()
            if attrs.map_state == X.IsViewable and attrs.override_redirect and candidate.get_geometry().width >= 900:
                windows.append(candidate)
        except error.BadWindow:
            continue
    return windows


def clipboard():
    try:
        return root.clipboard_get().strip() == "MenuOCR Linux screen test"
    except tk.TclError:
        return False


try:
    until(lambda: any(title(w) == "MenuOCR" for w in screen.query_tree().children))
    root.focus_force()
    root.update()
    combo = [("Control_L", True), ("Shift_L", True), ("o", True), ("o", False),
             ("Shift_L", False), ("Control_L", False)]
    keys(combo)
    until(overlay)
    time.sleep(.25)
    keys([("Escape", True), ("Escape", False)])
    until(lambda: not overlay())
    root.focus_force()
    root.update()
    time.sleep(.25)
    keys(combo)
    until(overlay)
    time.sleep(.25)
    time.sleep(.1)
    xtest.fake_input(conn, X.MotionNotify, x=48, y=500)
    xtest.fake_input(conn, X.ButtonPress, 1)
    xtest.fake_input(conn, X.MotionNotify, x=716, y=655)
    xtest.fake_input(conn, X.ButtonRelease, 1)
    conn.sync()
    until(clipboard, timeout=18)
finally:
    app.terminate()
    app.wait(timeout=5)
    conn.close()
    root.destroy()
print("Passed OCR, QR, blank image handling, X11 global shortcut, Escape and clipboard.")
