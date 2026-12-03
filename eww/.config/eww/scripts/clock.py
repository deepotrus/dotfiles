#!/usr/bin/env python3
"""Analog clock face for the eww bar (deflisten).

Draws an SVG with the current time in pywal colours (face = color2, hands =
foreground) to ~/.cache/eww/clock/, prints its path, and prints a new path when
the minute or the pywal palette (~/.cache/wal/colors.json) changes. The path
changes every time, so eww's image widget loads the new file; older files are
deleted.
"""
import json
import math
import os
import time
from pathlib import Path

CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
OUT_DIR = CACHE / "eww" / "clock"
WAL_JSON = CACHE / "wal" / "colors.json"
FALLBACK = {"face": "#6c7a92", "hand": "#e4ecf6"}


def palette():
    try:
        wal = json.loads(WAL_JSON.read_text())
        return {"face": wal["colors"]["color2"], "hand": wal["special"]["foreground"]}
    except (OSError, ValueError, KeyError):
        return FALLBACK


def hand(angle_deg, length, width, color):
    a = math.radians(angle_deg - 90)
    x = 50 + length * math.cos(a)
    y = 50 + length * math.sin(a)
    return (f'<line x1="50" y1="50" x2="{x:.1f}" y2="{y:.1f}" stroke="{color}" '
            f'stroke-width="{width}" stroke-linecap="round"/>')


def svg(hours, minutes, colors):
    ticks = []
    for i in range(12):
        a = math.radians(i * 30 - 90)
        inner = 36 if i % 3 == 0 else 40
        ticks.append(f'<line x1="{50 + inner * math.cos(a):.1f}" y1="{50 + inner * math.sin(a):.1f}" '
                     f'x2="{50 + 44 * math.cos(a):.1f}" y2="{50 + 44 * math.sin(a):.1f}" '
                     f'stroke="{colors["hand"]}" stroke-opacity="0.55" stroke-width="3" '
                     f'stroke-linecap="round"/>')
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
        f'<circle cx="50" cy="50" r="47" fill="{colors["face"]}" fill-opacity="0.30" '
        f'stroke="{colors["face"]}" stroke-width="4"/>'
        + "".join(ticks)
        + hand((hours % 12) * 30 + minutes * 0.5, 24, 8, colors["hand"])
        + hand(minutes * 6, 36, 5, colors["hand"])
        + f'<circle cx="50" cy="50" r="5" fill="{colors["face"]}"/>'
        "</svg>"
    )


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    last_key = None
    while True:
        now = time.localtime()
        colors = palette()
        key = (now.tm_hour, now.tm_min, colors["face"], colors["hand"])
        if key != last_key:
            last_key = key
            name = f"clock-{now.tm_hour:02d}{now.tm_min:02d}-{colors['face'][1:]}{colors['hand'][1:]}.svg"
            path = OUT_DIR / name
            path.write_text(svg(now.tm_hour, now.tm_min, colors))
            for old in OUT_DIR.glob("clock-*.svg"):
                if old != path:
                    old.unlink(missing_ok=True)
            try:
                print(path, flush=True)
            except BrokenPipeError:
                return
        time.sleep(1)


if __name__ == "__main__":
    main()
