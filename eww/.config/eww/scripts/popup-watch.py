#!/usr/bin/env python3
"""popup-watch.py - close an eww popup on a mouse click outside it.

    popup-watch.py WINDOW [COMMAND...]

Started when a popup opens: by popup.sh (calendar, kbdmenu) and picker.sh
(picker). These are unmanaged windows that never have the keyboard focus, so
"lost focus" is a click (left, middle or right button) anywhere else. Ends
when the popup is closed, by this script or in any other way.

WINDOW   eww window to watch (X11 title "Eww - WINDOW")
COMMAND  run for the click outside (default: ~/.cargo/bin/eww close WINDOW)

The pointer is read 30 times a second while the popup is open; nothing is
grabbed, the click still reaches the window under it. Before closing, the
time (ms) is written to ~/.cache/eww-popups/WINDOW-closed: the toggle scripts
do not reopen within a second (the click was on the popup's own bar button).

Needs python3-gi and xdotool.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

import gi

gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib  # noqa: E402

POLL_MS = 33
ALIVE_EVERY = 30          # polls between two "is the window still there" checks
BUTTONS = (Gdk.ModifierType.BUTTON1_MASK | Gdk.ModifierType.BUTTON2_MASK
           | Gdk.ModifierType.BUTTON3_MASK)
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
STAMPS = CACHE / "eww-popups"


def window_rect(title):
    """(x, y, width, height) of the window with this exact title, None if absent."""
    found = subprocess.run(["xdotool", "search", "--name", f"^{title}$"],
                           capture_output=True, text=True).stdout.split()
    if not found:
        return None
    shell = subprocess.run(["xdotool", "getwindowgeometry", "--shell", found[0]],
                           capture_output=True, text=True).stdout
    values = dict(line.split("=", 1) for line in shell.splitlines() if "=" in line)
    try:
        return tuple(int(values[k]) for k in ("X", "Y", "WIDTH", "HEIGHT"))
    except (KeyError, ValueError):
        return None


def inside(rect, x, y):
    left, top, width, height = rect
    return left <= x < left + width and top <= y < top + height


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    name = sys.argv[1]
    command = sys.argv[2:] or [str(Path.home() / ".cargo/bin/eww"), "close", name]
    title = f"Eww - {name}"

    rect = None
    for _ in range(40):                 # the window appears shortly after "eww open"
        rect = window_rect(title)
        if rect:
            break
        time.sleep(0.05)
    if rect is None:
        sys.exit(f"popup-watch: no window titled '{title}'")

    display = Gdk.Display.get_default()
    pointer = display.get_default_seat().get_pointer()
    root = Gdk.get_default_root_window()
    loop = GLib.MainLoop()
    state = {"rect": rect, "polls": 0,
             # a button already held when the picker opens is not a click outside
             "down": bool(root.get_device_position(pointer)[3] & BUTTONS)}

    def poll():
        state["polls"] += 1
        if state["polls"] % ALIVE_EVERY == 0:
            state["rect"] = window_rect(title)
            if state["rect"] is None:   # closed in another way (button, shortcut)
                loop.quit()
                return False
        _window, x, y, mask = root.get_device_position(pointer)
        down = bool(mask & BUTTONS)
        pressed = down and not state["down"]
        state["down"] = down
        if pressed and not inside(state["rect"], x, y):
            if window_rect(title) is not None:
                STAMPS.mkdir(parents=True, exist_ok=True)
                (STAMPS / f"{name}-closed").write_text(str(int(time.time() * 1000)))
                subprocess.run(command)
            loop.quit()
            return False
        return True

    GLib.timeout_add(POLL_MS, poll)
    loop.run()


if __name__ == "__main__":
    main()
