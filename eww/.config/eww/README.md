# eww widgets

Config for [eww](https://github.com/elkowar/eww) (built from `~/.clones/eww`, binary in
`~/.cargo/bin/eww`). One daemon serves every window defined in this folder.

## Files

| File | Contents |
|---|---|
| `eww.yuck` | Includes the parts below |
| `notes.yuck`, `_notes.scss` | Sticky notes (window `notes`) |
| `bar.yuck`, `_bar.scss` | Vertical bar on the left of the primary monitor (window `bar`), popups `calendar`, `kbdmenu` |
| `picker.yuck`, `_picker.scss` | Theme picker (window `picker`) |
| `eww.scss` | Imports `wal` (pywal colours), tooltip/menu styles and the partials |
| `scripts/notes.py` | Sticky notes: `list`, `new`, `edit <file>`, `delete <file>` |
| `scripts/wal-colors.py` | Streams pywal colors to the notes (live, no reload) |
| `scripts/wm.py` | Workspaces and windows (libwnck), window icons, hides tray apps |
| `scripts/kbd-layout.py` | Keyboard layout: current group, `set N`, `next` |
| `scripts/volume.sh`, `network.sh`, `bluetooth.sh` | Event listeners (pactl, nmcli, bluez) |
| `scripts/clock.py` | Analog clock face as SVG, one per minute |
| `scripts/picker.sh` | Theme picker data and actions on top of `bin/themesel` |
| `scripts/popup.sh` | Opens/closes the calendar and the layout menu (bar buttons) |
| `scripts/popup-watch.py` | Closes a popup (picker, calendar, layout menu) on a click outside it |
| `scripts/choose-image.py` | File dialog of the picker's **+ Add** |

## Windows

### `notes` — sticky notes

- Shown at the top right of monitor 0 (DP-0), below other windows, on all workspaces.
- Each note is a text file in `~/.local/share/sticky-notes/*.txt`. The first line is the title,
  the rest is the body. The widget re-reads the folder every 2 s.
- **+ New note** creates a file and opens it in mousepad (set `NOTES_EDITOR` in the daemon's
  environment to use another editor).
- Click a note's text to edit it, click **×** to move it to `~/.local/share/sticky-notes/.trash/`.
- Colors come from pywal (`~/.cache/wal/colors.json`) and change within ~1 s after `wal`
  sets a new theme. The mapping (note = `color3`, text = background) is in
  `scripts/wal-colors.py`, function `widget_colors()`.
- Started at login, together with the bar, by `~/.config/autostart/eww.desktop`, which runs
  `~/.dotfiles/bin/eww-start` (XFCE: Settings → Session and Startup → Application Autostart).
  The entry is part of this stow package (`eww/.config/autostart/`), so `stow eww` installs it
  on every machine. `eww-start` also creates the per-machine link `wal.scss` →
  `~/.cache/wal/colors.scss` that `eww.scss` imports (git-ignored).
- The note texts are per machine and never in the repo (`~/.local/share/sticky-notes/`).
- picom: `~/.config/picom/picom.conf` has a rule for `name = 'Eww - notes'` that disables
  background blur and rounded corners on this window.

### `bar` — vertical bar (replaces xfce4-panel)

34 px wide, left edge of the primary monitor, reserves its space (maximised windows stay
clear). Frosted glass: picom rule `name = 'Eww - bar'`. Top to bottom:

- **Debian logo**: start menu (rofi, theme `startmenu.rasi`, hover + single click); right
  click: SSH launcher.
- **Palette**: theme picker (also Super+T).
- **Graph**: task network popup (`bin/notenet-view`, a WebKit window showing the local
  notenet server (`~/notenet`) `http://127.0.0.1:8737`). It stays open when another window gets the focus;
  the × in its top bar or a second click on the bar button closes it. Needs
  `gir1.2-webkit2-4.1` and the `notenet-local` user service from `~/notenet`. picom rule
  `name = 'notenet-view'` (opacity, blur).
  The number under the icon is the open tasks of the project selected in the popup
  (`scripts/notenet-count.sh`, every 10 s; nothing when 0 or the service is down; needs `jq`).
  Links in a task's description open in the browser.
- **Workspaces**: click to switch, scroll to move.
- **Windows of the current workspace**: click focuses, click on the active one minimises,
  middle click closes. Apps with a tray icon (Telegram) are left out.
- **Tray** (StatusNotifierItem): eww owns `org.kde.StatusNotifierWatcher` once the panel is
  gone. Blueman's own tray icon is off (`gsettings set org.blueman.general plugin-list
  "['!StatusIcon']"`, per machine).
- **Volume**: scroll ±5 %, click mute, right click pavucontrol. **Bluetooth**: blueman-manager.
  **Network**: nm-connection-editor. **Keyboard layout**: menu (us altgr-intl / it, from
  the tracked `keyboard-layout.xml`). **Clock**: calendar.

### `picker` — theme picker

Opened by the bar's palette button or Super+T (`picker.sh toggle`, shortcut in the tracked
`xfce4-keyboard-shortcuts.xml`). Fixed size: 3×3 thumbnails, the rest scrolls.
Closed by its ×, by the bar button or Super+T, and by a click anywhere outside it
(`popup-watch.py`, started by `picker.sh` on open).

- **Dark / Light** tabs; the current theme has an accent frame.
- Hover: palette of that wallpaper in the strip below (pywal's cached scheme, the same one
  `themesel apply` uses; missing ones are computed in the background).
- **Click**: switch to it (`themesel apply`): crossfade of ~0.7–0.9 s, no spinner.
- **+ Add**: pick an image (`choose-image.py`, starts in `~/Pictures`); its themes (pywal
  palette, GTK, suru icons, Telegram) are generated for the current tab, ~30 s with a small
  spinner, then the picker reopens with it. Errors: notification, `~/.cache/themesel/add.log`.
- **Right click**: delete (with confirmation; not the current theme). GTK/icon themes and
  caches are removed, the wallpaper goes to the trash.

The switch itself is `bin/themesel` (see `themesel -h`); the crossfade is `bin/theme-fade`
(picture of the old desktop, picom rule `themesel-fade` fades it out once xfdesktop has
repainted). `themesel apply --no-fade` switches without it.

## Setting up another machine

1. eww with the patch: `~/.dotfiles/eww-build/build.sh` (needs cargo and the GTK3 dev
   packages, see the eww docs). If an older eww daemon is running, stop it by PID
   (`pgrep -a eww`).
2. `stow eww` (config and autostart). After a rename of the autostart entry: `stow -D eww`,
   then `stow eww`.
3. Packages used by the scripts: `gir1.2-wnck-3.0 python3-gi wmctrl xdotool pamixer jq
   imagemagick libnotify-bin`, and the font "JetBrainsMono Nerd Font Propo".
4. `~/.dotfiles/bin/eww-start` (or log out and in): creates the `wal.scss` link, opens notes and
   bar.
5. Retire the panel: `~/.dotfiles/bin/xfce-panel-off` (removes it from the session and quits it;
   `--undo` brings it back). Then restart eww once so its tray starts clean: stop the daemon by
   PID and run `eww-start` again.
6. Blueman tray icon off: `gsettings set org.blueman.general plugin-list "['!StatusIcon']"`.
7. Telegram: point it once at `~/.cache/walogram/wal.tdesktop-theme` (see the main README).
8. New themes need `themegen` set up (`themegen/README.md`).

## Commands

### Daemon

```sh
eww daemon            # start the daemon (eww open also starts it if needed)
eww ping              # check that the daemon is running (prints "pong")
eww kill              # stop the daemon and close all its windows
eww reload            # re-read eww.yuck / eww.scss (reopens all open windows)
eww reload-css        # re-read only the styles, windows stay open (dotfiles patch)
eww logs              # follow the log (Ctrl+C to stop); look here when something breaks
```

Saving `eww.yuck` or `eww.scss` triggers a reload automatically.

### Windows

```sh
eww list-windows      # all windows defined in this config (open or not)
eww active-windows    # windows that are open now, as "<id>: <name>"

eww close notes       # close the sticky notes
eww open notes        # reopen them
eww open --toggle notes   # open if closed, close if open
eww close-all         # close all windows, keep the daemon running
```

### Inspecting variables

```sh
eww get notes         # the notes as JSON
eww get wal           # the current pywal colors used by the notes
eww state             # all variables of the open windows
eww inspector         # GTK inspector, to debug CSS
```

## Notes

- Commands without `-c` use this folder (`~/.config/eww`). A config in another folder needs
  `eww -c <folder> <command>` and runs its own separate daemon.
- eww is built with a dotfiles patch that adds `eww reload-css` (restyle the open windows in
  place; `themesel` uses it after a theme change instead of `eww reload`, which reopens every
  window). Build / update: `~/.dotfiles/eww-build/build.sh` (`--update` pulls upstream first),
  patches in `~/.dotfiles/eww-build/*.patch`.
- After installing a new eww binary, stop the old daemon by its PID (`pgrep -a eww`), not with
  `eww kill`: a patched client and an unpatched daemon disagree on the command numbers, and
  `eww kill` then only prints the daemon's state. Then start again with `~/.dotfiles/bin/eww-start`.
