#!/usr/bin/env python3
"""Helper for the eww sticky-notes widget.

Notes are plain text files in NOTES_DIR (default ~/.local/share/sticky-notes).
The first line of a file is the note title, the rest is the body.

Usage:
  notes.py list           print all notes as JSON (used by defpoll)
  notes.py new            create a new note and open it in the editor
  notes.py edit <path>    open a note in the editor
  notes.py delete <path>  move a note to NOTES_DIR/.trash
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

NOTES_DIR = Path(os.environ.get("NOTES_DIR", Path.home() / ".local/share/sticky-notes"))
EDITOR = os.environ.get("NOTES_EDITOR", "mousepad")
MAX_BODY_CHARS = 400


def list_notes():
    NOTES_DIR.mkdir(parents=True, exist_ok=True)
    notes = []
    files = sorted(NOTES_DIR.glob("*.txt"), key=lambda p: p.stat().st_mtime, reverse=True)
    for path in files:
        try:
            text = path.read_text(errors="replace").strip()
        except OSError:
            continue
        lines = text.splitlines()
        title = lines[0].strip() if lines else "(empty note)"
        body = "\n".join(lines[1:]).strip()
        if len(body) > MAX_BODY_CHARS:
            body = body[:MAX_BODY_CHARS] + " …"
        notes.append({"path": str(path), "title": title, "body": body})
    print(json.dumps(notes))


def open_in_editor(path):
    # Detach so eww's onclick timeout does not kill the editor.
    subprocess.Popen(
        [EDITOR, str(path)],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def checked_note_path(arg):
    path = Path(arg).resolve()
    if path.parent != NOTES_DIR.resolve() or path.suffix != ".txt":
        sys.exit(f"refusing to touch {path}: not a note in {NOTES_DIR}")
    return path


def new_note():
    NOTES_DIR.mkdir(parents=True, exist_ok=True)
    path = NOTES_DIR / time.strftime("note-%Y%m%d-%H%M%S.txt")
    path.write_text("New note\n")
    open_in_editor(path)


def delete_note(arg):
    path = checked_note_path(arg)
    trash = NOTES_DIR / ".trash"
    trash.mkdir(exist_ok=True)
    shutil.move(str(path), str(trash / path.name))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    action = sys.argv[1]
    if action == "list":
        list_notes()
    elif action == "new":
        new_note()
    elif action == "edit" and len(sys.argv) == 3:
        open_in_editor(checked_note_path(sys.argv[2]))
    elif action == "delete" and len(sys.argv) == 3:
        delete_note(sys.argv[2])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
