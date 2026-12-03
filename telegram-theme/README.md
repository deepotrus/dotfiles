# telegram-theme

Telegram Desktop theme from the pywal colours and the wallpaper, run by `themesel`
(`bin/telegram-theme` is the launcher). It replaces
[walogram](https://github.com/thirtysixpw/walogram): the output is byte-for-byte the
same theme, but made in Python (~0.25 s instead of ~1.2 s) and cached per palette and
wallpaper (~0.03 s on later switches).

- `constants.tdesktop-theme`: copied from walogram 1.3.0 (MIT, see `LICENSE`). It maps
  Telegram's theme keys to the generated `colorN` / `colorLighterN_D` /
  `colorDarkerN_D` / `colorAlphaN_AA` variables.
- Output: `~/.cache/walogram/wal.tdesktop-theme`, the same path walogram used, so
  Telegram's setup stays the same. On a new machine, apply it once in Telegram:
  Settings > Chat Settings > (⋮) > Choose from file.
- Cache: `~/.cache/telegram-theme/` (`backgrounds/`, `themes/`, ~0.75 MB per
  wallpaper). Safe to delete; it is rebuilt on the next switch.
- Needs only `python3` and ImageMagick's `convert`.
