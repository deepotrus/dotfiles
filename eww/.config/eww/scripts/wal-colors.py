#!/usr/bin/env python3
"""Stream pywal colors to eww (used by deflisten in eww.yuck).

Prints one JSON line with the widget colors at start, and a new line every
time ~/.cache/wal/colors.json changes. eww updates the inline styles of the
open widgets from it, so no `eww reload` (which reopens windows) is needed.

Change the mapping in widget_colors() to pick other wal colors.
"""
import json
import os
import sys
import time
from pathlib import Path

WAL_JSON = Path(os.environ.get("WAL_COLORS_JSON", Path.home() / ".cache/wal/colors.json"))
POLL_SECONDS = 1.0

# Used when the wal file is missing or unreadable (the original yellow notes).
FALLBACK = {
    "note_bg": "#fff59d",
    "note_fg": "#333333",
    "button_bg": "rgba(40, 40, 40, 0.75)",
    "button_fg": "#f5f5f5",
}


def hex_to_rgba(hex_color, alpha):
    h = hex_color.lstrip("#")
    r = int(h[0:2], 16)
    g = int(h[2:4], 16)
    b = int(h[4:6], 16)
    return f"rgba({r}, {g}, {b}, {alpha})"


def widget_colors(wal):
    special = wal["special"]
    colors = wal["colors"]
    return {
        "note_bg": colors["color3"],
        "note_fg": special["background"],
        "button_bg": hex_to_rgba(special["background"], 0.75),
        "button_fg": special["foreground"],
    }


def read_colors():
    try:
        wal = json.loads(WAL_JSON.read_text())
        return widget_colors(wal)
    except (OSError, ValueError, KeyError, IndexError):
        # Missing file, or wal is in the middle of rewriting it.
        return None


def main():
    last_line = None
    while True:
        colors = read_colors()
        if colors is None and last_line is None:
            colors = FALLBACK
        if colors is not None:
            line = json.dumps(colors)
            if line != last_line:
                print(line, flush=True)
                last_line = line
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, BrokenPipeError):
        sys.exit(0)
