#!/bin/bash
# Small popups of the bar (eww windows "calendar", "kbdmenu").
#
# Usage:
#   popup.sh toggle <window>    open it, or close it when it is open
#
# An open popup is closed by a click anywhere outside it (popup-watch.py,
# started here). That click may be on the popup's own bar button: the watcher
# closes the popup on the press and this script runs on the release, so it
# does not reopen a popup the watcher closed less than a second ago.

set -uo pipefail

EWW="$HOME/.cargo/bin/eww"
CACHE="${XDG_CACHE_HOME:-$HOME/.cache}"

just_closed() {
    local stamp now
    stamp="$(cat "$CACHE/eww-popups/$1-closed" 2> /dev/null)"
    now="$(date +%s%3N)"
    [[ "$stamp" =~ ^[0-9]+$ ]] && [ $((now - stamp)) -lt 1000 ]
}

case "${1:-}" in
    toggle)
        window="${2:?window}"
        if "$EWW" active-windows 2> /dev/null | grep -q "^$window:"; then
            "$EWW" close "$window"
        elif ! just_closed "$window"; then
            "$EWW" open "$window"
            setsid -f "$(dirname "$0")/popup-watch.py" "$window" > /dev/null 2>&1
        fi
        ;;
    *)
        sed -n '2,/^$/p' "$0" | sed 's/^# \{0,1\}//'
        exit 2
        ;;
esac
