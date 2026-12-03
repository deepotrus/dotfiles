#!/usr/bin/env python3
"""telegram-theme - Telegram Desktop theme from the pywal colours and wallpaper.

Replacement for walogram (https://github.com/thirtysixpw/walogram, MIT, see
LICENSE): same theme file, made in Python instead of ~700 bash subshells, and
cached per palette + wallpaper.

    telegram-theme [--colors FILE] [--wallpaper FILE] [--output FILE]
    telegram-theme --forget WALLPAPER     remove its cache entries (themesel delete)

Defaults: ~/.cache/wal/colors.json, the wallpaper in ~/.cache/wal/wal, output
~/.cache/walogram/wal.tdesktop-theme (the file Telegram was pointed at once,
"Settings > Chat settings > Choose from file"), the same path walogram used.

The theme file is a zip with:
  colors.tdesktop-theme  colour variants (as walogram's gencolors) + constants.tdesktop-theme
  background.jpg         the wallpaper resized to 1920x1080 (chat background)

Cache (~/.cache/telegram-theme):
  backgrounds/<key>.jpg              resized wallpaper, key = path + size + mtime
  themes/<bgkey>-<key>.tdesktop-theme finished theme, key = colours + constants
A cached theme is only copied to the output (~0.02 s); a new one takes ~0.25 s,
mostly the resize.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.realpath(__file__))
CONSTANTS = os.path.join(HERE, "constants.tdesktop-theme")
CACHE_HOME = os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache"))
CACHE = os.path.join(CACHE_HOME, "telegram-theme")
WAL = os.path.join(CACHE_HOME, "wal")

# Same as walogram: color6 has no variants, 9 shades, 15 alpha steps
COLORS = [0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15]
DIVISIONS = [10, 20, 30, 40, 50, 60, 70, 80, 90]
ALPHAS = ["00", "11", "22", "33", "44", "55", "66", "77", "88", "99",
          "aa", "bb", "cc", "dd", "ee"]


def shade(color, division, lighter):
    """walogram's integer maths: channel +/- channel * (division/10) / 10."""
    out = "#"
    for pos in (1, 3, 5):
        c = int(color[pos:pos + 2], 16)
        step = c * (division // 10) // 10
        c = min(c + step, 255) if lighter else c - step
        out += f"{c:02x}"
    return out


def colors_text(colors):
    lines = []
    for i in COLORS:
        c = colors[f"color{i}"]
        lines.append(f"// color{i}: original")
        lines.append(f"color{i}: {c};")
        lines.append(f"// color{i}: lighter and darker variants")
        for d in DIVISIONS:
            lines.append(f"colorLighter{i}_{d}: {shade(c, d, True)};")
            lines.append(f"colorDarker{i}_{d}: {shade(c, d, False)};")
        lines.append(f"// color{i}: alpha variants")
        for a in ALPHAS:
            lines.append(f"colorAlpha{i}_{a}: {c}{a};")
        lines.append("")
    with open(CONSTANTS, encoding="utf-8") as f:
        return "\n".join(lines) + "\n" + f.read()


def key(*parts):
    return hashlib.sha1("\0".join(parts).encode()).hexdigest()[:16]


def background_key(wallpaper):
    st = os.stat(wallpaper)
    return key(wallpaper, str(st.st_size), str(st.st_mtime_ns))


def forget(wallpaper):
    """Remove the cached background and themes of a wallpaper."""
    bgkey = background_key(wallpaper)
    removed = 0
    for sub, prefix in (("backgrounds", bgkey + "."), ("themes", bgkey + "-")):
        folder = os.path.join(CACHE, sub)
        if not os.path.isdir(folder):
            continue
        for name in os.listdir(folder):
            if name.startswith(prefix):
                os.remove(os.path.join(folder, name))
                removed += 1
    print(f"telegram-theme: removed {removed} cache file(s) of {wallpaper}")


def background(wallpaper):
    path = os.path.join(CACHE, "backgrounds", background_key(wallpaper) + ".jpg")
    if not os.path.isfile(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp.jpg"
        subprocess.run(["convert", wallpaper, "-resize", "1920x1080", tmp],
                       check=True, stderr=subprocess.DEVNULL)
        os.replace(tmp, path)
    return path


def atomic_copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(dst), suffix=".tmp")
    os.close(fd)
    shutil.copyfile(src, tmp)
    os.replace(tmp, dst)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--colors", default=os.path.join(WAL, "colors.json"))
    ap.add_argument("--wallpaper", help="default: the path in ~/.cache/wal/wal")
    ap.add_argument("--output", default=os.path.join(CACHE_HOME, "walogram", "wal.tdesktop-theme"))
    ap.add_argument("--forget", metavar="WALLPAPER", help="remove the cache entries of a wallpaper")
    args = ap.parse_args()

    if args.forget:
        forget(os.path.realpath(args.forget))
        return

    with open(args.colors) as f:
        colors = json.load(f)["colors"]
    wallpaper = args.wallpaper
    if not wallpaper:
        with open(os.path.join(WAL, "wal")) as f:
            wallpaper = f.read().strip()
    wallpaper = os.path.realpath(wallpaper)
    if not os.path.isfile(wallpaper):
        sys.exit(f"telegram-theme: wallpaper not found: {wallpaper}")

    bg = background(wallpaper)
    with open(CONSTANTS, "rb") as f:
        constants_hash = hashlib.sha1(f.read()).hexdigest()
    theme = os.path.join(CACHE, "themes", background_key(wallpaper) + "-"
                         + key(json.dumps(colors, sort_keys=True), constants_hash)
                         + ".tdesktop-theme")
    cached = os.path.isfile(theme)
    if not cached:
        os.makedirs(os.path.dirname(theme), exist_ok=True)
        tmp = theme + ".tmp"
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(bg, "background.jpg")
            z.writestr("colors.tdesktop-theme", colors_text(colors))
        os.replace(tmp, theme)

    atomic_copy(theme, args.output)
    print(f"telegram-theme: {'cached' if cached else 'generated'} {args.output}")


if __name__ == "__main__":
    main()
