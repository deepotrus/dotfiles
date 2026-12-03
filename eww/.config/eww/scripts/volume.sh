#!/bin/bash
# Volume of the default output for the eww bar (deflisten).
# Prints {"volume": 42, "muted": false} at start and after every change
# reported by "pactl subscribe" (PipeWire via its PulseAudio server).
#
# Actions (onclick/onscroll in bar.yuck) use pamixer directly:
#   pamixer -t          toggle mute
#   pamixer -i 5 / -d 5 volume up / down

print_state() {
    local volume muted
    volume="$(pamixer --get-volume 2> /dev/null || echo 0)"
    # --get-mute prints true/false and exits 1 when not muted
    muted="$(pamixer --get-mute 2> /dev/null || true)"
    [ "$muted" = "true" ] || muted="false"
    printf '{"volume": %s, "muted": %s}\n' "$volume" "$muted"
}

print_state
# sink: volume/mute changes; server: default output changed
pactl subscribe 2> /dev/null | while read -r line; do
    case "$line" in
        *"on sink "*|*"on server"*) print_state || exit 0 ;;
    esac
done
