#!/usr/bin/env python3
"""Workspaces and windows for the eww bar (deflisten), via libwnck.

Prints one JSON line at start and one per change:
  {"workspaces": [{"n": 0, "current": true, "occupied": true}, ...],
   "windows":    [{"id": 123, "title": "...", "class": "kitty",
                   "active": false, "minimized": false, "icon": "/path.svg"}, ...]}

"windows" lists only the windows of the current workspace (pinned ones included),
without docks, desktops, menus and windows that ask to stay out of taskbars.
Windows of apps that have a tray icon (Telegram) are left out as well: the tray
already shows them. They are matched by process id: the owner of each item
registered with org.kde.StatusNotifierWatcher against the window's _NET_WM_PID.

Icons follow the current GTK icon theme (the pywal icon theme set by themesel):
the window class is looked up in the icon theme, then the Icon= of the matching
.desktop file; when both fail the window's own icon is saved as a PNG in
~/.cache/eww/icons/. When the icon theme changes, icons are resolved again.

libwnck is the library the XFCE pager and task list use; it follows every
change (titles, a window moving to another workspace) through X events.
"""
import json
import os
import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Wnck", "3.0")
from gi.repository import Gio, GLib, Gtk, Wnck  # noqa: E402

ICON_SIZE = 32
CACHE_DIR = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "eww" / "icons"

SKIPPED_TYPES = {
    Wnck.WindowType.DESKTOP,
    Wnck.WindowType.DOCK,
    Wnck.WindowType.MENU,
    Wnck.WindowType.SPLASHSCREEN,
    Wnck.WindowType.TOOLBAR,
}

WATCHER = "org.kde.StatusNotifierWatcher"

screen = Wnck.Screen.get_default()
icon_theme = Gtk.IconTheme.get_default()
icon_cache = {}          # class key -> icon path
tray_pids = set()        # processes that own a tray icon
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
last_output = None
pending = False


def listed(window):
    return (window.get_window_type() not in SKIPPED_TYPES
            and not window.is_skip_tasklist())


def refresh_tray_pids(*_args):
    """Process ids of the apps with a tray icon (empty without a tray watcher)."""
    global tray_pids
    pids = set()
    try:
        reply = bus.call_sync(WATCHER, "/StatusNotifierWatcher",
                              "org.freedesktop.DBus.Properties", "Get",
                              GLib.Variant("(ss)", (WATCHER, "RegisteredStatusNotifierItems")),
                              None, Gio.DBusCallFlags.NONE, 1000, None)
        items = reply.unpack()[0]
    except GLib.Error:
        items = []
    for item in items:
        # ":1.132/StatusNotifierItem" or "org.kde.StatusNotifierItem-123-1/..."
        name = item.split("/", 1)[0]
        try:
            reply = bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus",
                                  "org.freedesktop.DBus", "GetConnectionUnixProcessID",
                                  GLib.Variant("(s)", (name,)),
                                  None, Gio.DBusCallFlags.NONE, 1000, None)
            pids.add(reply.unpack()[0])
        except GLib.Error:
            pass
    tray_pids = pids
    schedule()


def themed_icon_path(names):
    for name in names:
        if not name:
            continue
        info = icon_theme.lookup_icon(name, ICON_SIZE, 0)
        if info:
            return info.get_filename()
    return None


def desktop_icon_names(class_names):
    """Icon names from the .desktop file matching one of the class names."""
    for class_name in class_names:
        if not class_name:
            continue
        for group in Gio.DesktopAppInfo.search(class_name):
            for desktop_id in group:
                try:
                    info = Gio.DesktopAppInfo.new(desktop_id)
                except TypeError:
                    continue
                if info is None:
                    continue
                icon = info.get_icon()
                if isinstance(icon, Gio.ThemedIcon):
                    return icon.get_names()
                if isinstance(icon, Gio.FileIcon):
                    return [icon.get_file().get_path()]
            break  # only the best-scoring group
    return []


def window_icon(window):
    instance = (window.get_class_instance_name() or "").lower()
    group = (window.get_class_group_name() or "").lower()
    key = instance or group or str(window.get_xid())
    if key in icon_cache:
        return icon_cache[key]

    path = themed_icon_path([instance, group])
    if path is None:
        names = desktop_icon_names([instance, group])
        files = [n for n in names if n.startswith("/")]
        path = files[0] if files else themed_icon_path(names)
    if path is None:
        pixbuf = window.get_icon()
        if pixbuf is not None:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            out = CACHE_DIR / f"{key}.png"
            pixbuf.savev(str(out), "png", [], [])
            path = str(out)
    if path is None:
        # eww's image widget needs a real file
        path = themed_icon_path(["application-x-executable", "image-missing"])
    icon_cache[key] = path or ""
    return icon_cache[key]


def state():
    current = screen.get_active_workspace()
    windows = [w for w in screen.get_windows() if listed(w)]

    workspaces = []
    for ws in screen.get_workspaces():
        occupied = any(w.get_workspace() == ws for w in windows)
        workspaces.append({"n": ws.get_number(), "current": ws == current, "occupied": occupied})

    active = screen.get_active_window()
    shown = []
    for w in windows:
        if current is not None and not w.is_on_workspace(current):
            continue
        if w.get_pid() in tray_pids:
            continue
        shown.append({
            "id": w.get_xid(),
            "title": w.get_name() or "",
            "class": w.get_class_group_name() or "",
            "active": active is not None and w.get_xid() == active.get_xid(),
            "minimized": w.is_minimized(),
            "icon": window_icon(w),
        })
    return {"workspaces": workspaces, "windows": shown}


def emit():
    global last_output, pending
    pending = False
    out = json.dumps(state(), ensure_ascii=False)
    if out != last_output:
        last_output = out
        try:
            print(out, flush=True)
        except BrokenPipeError:
            # eww closed the listener (reload or daemon stopped)
            os._exit(0)
    return False


def schedule(*_args):
    """Coalesce bursts of wnck signals into one output (50 ms)."""
    global pending
    if not pending:
        pending = True
        GLib.timeout_add(50, emit)


def watch_window(window):
    for signal in ("name-changed", "state-changed", "workspace-changed",
                   "icon-changed", "class-changed", "type-changed"):
        window.connect(signal, schedule)


def on_window_opened(_screen, window):
    watch_window(window)
    schedule()


def on_icon_theme_changed(_theme):
    icon_cache.clear()
    schedule()


def main():
    screen.force_update()
    for w in screen.get_windows():
        watch_window(w)
    for signal in ("active-workspace-changed", "active-window-changed",
                   "window-closed", "workspace-created", "workspace-destroyed"):
        screen.connect(signal, schedule)
    screen.connect("window-opened", on_window_opened)
    icon_theme.connect("changed", on_icon_theme_changed)
    # tray icons appear/disappear: refresh the process ids (also when the
    # watcher itself restarts, e.g. xfce4-panel replaced by eww)
    for signal in ("StatusNotifierItemRegistered", "StatusNotifierItemUnregistered"):
        bus.signal_subscribe(WATCHER, WATCHER, signal, "/StatusNotifierWatcher",
                             None, Gio.DBusSignalFlags.NONE, refresh_tray_pids)
    bus.signal_subscribe("org.freedesktop.DBus", "org.freedesktop.DBus", "NameOwnerChanged",
                         "/org/freedesktop/DBus", WATCHER, Gio.DBusSignalFlags.NONE,
                         refresh_tray_pids)
    refresh_tray_pids()
    emit()
    try:
        Gtk.main()
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()
