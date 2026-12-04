#!/bin/bash
# Bar over or under fullscreen windows (pin button of the bar).
#
# Usage:
#   bar-top.sh toggle    switch the mode, remember it
#   bar-top.sh apply     set the remembered mode again (eww-start, after the bar
#                        is opened: a new bar window always starts "on top")
#   bar-top.sh status    print "on" or "off"
#
# on:  the bar stays above fullscreen windows (it covers their left edge)
# off: a fullscreen window covers the bar (default)
#
# The mode is the bar window's _NET_WM_STATE_ABOVE. xfwm4 stacks a dock below
# fullscreen windows and a dock with "above" over them. Maximized windows end
# at the bar in both modes.
# Remembered in ~/.local/state/eww/bar-on-top (per machine; no file = off).

set -uo pipefail

EWW="$HOME/.cargo/bin/eww"
STATE_FILE="${XDG_STATE_HOME:-$HOME/.local/state}/eww/bar-on-top"

status() {
    if [ "$(cat "$STATE_FILE" 2> /dev/null)" = "on" ]; then
        echo on
    else
        echo off
    fi
}

# Window id of the bar; waits up to 3 s for a bar that is just being opened
bar_window() {
    local id
    for _ in $(seq 30); do
        id="$(xdotool search --name '^Eww - bar$' 2> /dev/null | head -1)"
        if [ -n "$id" ]; then
            echo "$id"
            return 0
        fi
        sleep 0.1
    done
    return 1
}

apply() {
    local mode id
    mode="$(status)"
    if ! id="$(bar_window)"; then
        echo "bar-top.sh: no window 'Eww - bar'" >&2
        return 1
    fi
    if [ "$mode" = "on" ]; then
        wmctrl -i -r "$id" -b add,above
        "$EWW" update bar_on_top=true
    else
        wmctrl -i -r "$id" -b remove,above
        "$EWW" update bar_on_top=false
    fi
}

case "${1:-}" in
    toggle)
        mkdir -p "$(dirname "$STATE_FILE")"
        if [ "$(status)" = "on" ]; then
            echo off > "$STATE_FILE"
        else
            echo on > "$STATE_FILE"
        fi
        apply
        ;;
    apply)
        apply
        ;;
    status)
        status
        ;;
    *)
        sed -n '2,/^$/p' "$0" | sed 's/^# \{0,1\}//'
        exit 2
        ;;
esac
