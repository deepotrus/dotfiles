#!/usr/bin/env python3
"""choose-image.py - GTK file dialog for one image, with a preview.

    choose-image.py [--title TEXT] [START_DIR]

Prints the chosen path; exit code 1 when cancelled. Used by picker.sh (the
"Add" button of the theme picker). Starts in ~/Pictures by default.
"""
import argparse
import os
import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, Gtk  # noqa: E402

PREVIEW_SIZE = 260


def update_preview(dialog, preview):
    path = dialog.get_preview_filename()
    try:
        pix = GdkPixbuf.Pixbuf.new_from_file_at_size(path, PREVIEW_SIZE, PREVIEW_SIZE)
        preview.set_from_pixbuf(pix)
        dialog.set_preview_widget_active(True)
    except Exception:  # not an image, a folder, nothing selected
        dialog.set_preview_widget_active(False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", default="Add a wallpaper")
    ap.add_argument("start", nargs="?", default=os.path.expanduser("~/Pictures"))
    args = ap.parse_args()

    dialog = Gtk.FileChooserDialog(title=args.title, action=Gtk.FileChooserAction.OPEN)
    dialog.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Add", Gtk.ResponseType.OK)
    dialog.set_default_response(Gtk.ResponseType.OK)
    dialog.set_default_size(1000, 640)
    dialog.set_keep_above(True)
    if os.path.isdir(args.start):
        dialog.set_current_folder(args.start)

    images = Gtk.FileFilter()
    images.set_name("Images")
    for mime in ("image/jpeg", "image/png", "image/webp"):
        images.add_mime_type(mime)
    dialog.add_filter(images)

    preview = Gtk.Image()
    preview.set_margin_start(12)
    preview.set_margin_end(12)
    dialog.set_preview_widget(preview)
    dialog.set_use_preview_label(False)
    dialog.connect("update-preview", update_preview, preview)

    response = dialog.run()
    path = dialog.get_filename()
    dialog.destroy()
    if response != Gtk.ResponseType.OK or not path:
        sys.exit(1)
    print(path)


if __name__ == "__main__":
    main()
