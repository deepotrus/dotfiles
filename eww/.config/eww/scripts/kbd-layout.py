#!/usr/bin/env python3
"""Keyboard layout for the eww bar, through libX11's XKB functions (ctypes).

Usage:
  kbd-layout.py          print the state at start and on every change (polls
                         every 0.5 s; for deflisten), e.g.
                         {"current": "US", "layouts": [{"n": 0, "name": "US",
                          "variant": "altgr-intl", "current": true}, ...]}
  kbd-layout.py set N    switch to layout number N (the bar's layout menu)
  kbd-layout.py next     switch to the next configured layout

The layouts are the XKB groups set by XFCE (xfconf channel keyboard-layout,
XkbLayout "us,it"); their names come from "setxkbmap -query".
"""
import ctypes
import ctypes.util
import json
import subprocess
import sys
import time

XKB_USE_CORE_KBD = 0x0100
POLL_SECONDS = 0.5
LAYOUT_REFRESH_SECONDS = 5


class XkbStateRec(ctypes.Structure):
    _fields_ = [
        ("group", ctypes.c_ubyte),
        ("locked_group", ctypes.c_ubyte),
        ("base_group", ctypes.c_ushort),
        ("latched_group", ctypes.c_ushort),
        ("mods", ctypes.c_ubyte),
        ("base_mods", ctypes.c_ubyte),
        ("latched_mods", ctypes.c_ubyte),
        ("locked_mods", ctypes.c_ubyte),
        ("compat_state", ctypes.c_ubyte),
        ("grab_mods", ctypes.c_ubyte),
        ("compat_grab_mods", ctypes.c_ubyte),
        ("lookup_mods", ctypes.c_ubyte),
        ("compat_lookup_mods", ctypes.c_ubyte),
        ("ptr_buttons", ctypes.c_ushort),
    ]


xlib = ctypes.cdll.LoadLibrary(ctypes.util.find_library("X11"))
xlib.XOpenDisplay.restype = ctypes.c_void_p
xlib.XOpenDisplay.argtypes = [ctypes.c_char_p]
xlib.XkbGetState.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(XkbStateRec)]
xlib.XkbLockGroup.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint]
xlib.XFlush.argtypes = [ctypes.c_void_p]


def layouts():
    """[(layout, variant), ...] in XKB group order, from setxkbmap -query."""
    out = subprocess.run(["setxkbmap", "-query"], capture_output=True, text=True).stdout
    fields = {}
    for line in out.splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = [v.strip() for v in value.split(",")]
    names = fields.get("layout", ["?"])
    variants = fields.get("variant", [])
    return [(name, variants[i] if i < len(variants) else "") for i, name in enumerate(names)]


def current_group(display):
    state = XkbStateRec()
    xlib.XkbGetState(display, XKB_USE_CORE_KBD, ctypes.byref(state))
    return state.group


def state(names, group):
    group = group if group < len(names) else 0
    return json.dumps({
        "current": names[group][0].upper(),
        "layouts": [{"n": i, "name": name.upper(), "variant": variant, "current": i == group}
                    for i, (name, variant) in enumerate(names)],
    })


def main():
    display = xlib.XOpenDisplay(None)
    if not display:
        sys.exit("kbd-layout: cannot open X display")

    if len(sys.argv) > 1 and sys.argv[1] in ("next", "set"):
        names = layouts()
        if sys.argv[1] == "next":
            group = (current_group(display) + 1) % max(len(names), 1)
        else:
            group = int(sys.argv[2])
        xlib.XkbLockGroup(display, XKB_USE_CORE_KBD, group)
        xlib.XFlush(display)
        return

    names = layouts()
    refreshed = time.monotonic()
    last = None
    while True:
        if time.monotonic() - refreshed > LAYOUT_REFRESH_SECONDS:
            names = layouts()
            refreshed = time.monotonic()
        text = state(names, current_group(display))
        if text != last:
            last = text
            try:
                print(text, flush=True)
            except BrokenPipeError:
                return
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
