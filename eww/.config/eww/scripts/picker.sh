#!/bin/bash
# Theme picker (eww window "picker", picker.yuck) on top of bin/themesel.
#
# Usage:
#   picker.sh toggle            open (in the current theme's mode) or close
#   picker.sh open [dark|light] fill the picker and open it
#   picker.sh mode dark|light   switch the shown wallpapers (dark/light tabs)
#   picker.sh apply <file>      close the picker and apply the wallpaper
#   picker.sh delete <mode> <file>  delete a theme (themesel delete), refresh the picker
#   picker.sh add dark|light    close the picker, choose an image (choose-image.py),
#                               generate its themes (themesel generate, spinner),
#                               reopen the picker on that mode
#   picker.sh palettes <mode>   compute missing palettes (runs in the background)
#
# A click outside the open picker closes it (popup-watch.py, started on open).
#
# Data for the window (eww variables, set with "eww update"):
#   picker_mode      "dark" | "light"
#   picker_rows      wallpapers in rows of 3: [[{id, path, thumb, current}, ...], ...]
#   picker_palettes  {"<id>": ["#rrggbb", ...]} pywal palette per wallpaper (may be missing)
#   picker_hover     id under the mouse (palette strip), "" = the current theme
#   picker_current   id of the current theme in this mode ("" if it is the other mode)
#
# Thumbnails: ~/.cache/themesel/thumbs/<mode>-<id>.png, made once.
# Palettes: pywal's own cache (~/.cache/wal/schemes), the files "wal -i" reuses,
# so the preview is exactly what "themesel apply" sets. Missing ones are computed
# in the background with pywal's colors.get() (no theme is applied), and the
# picker is refreshed when they are ready.

set -uo pipefail

EWW="$HOME/.cargo/bin/eww"
THEMESEL="$HOME/.dotfiles/bin/themesel"
CACHE="${XDG_CACHE_HOME:-$HOME/.cache}"
THUMBS="$CACHE/themesel/thumbs"
SCHEMES="$CACHE/wal/schemes"
WAL_CURRENT="$CACHE/wal/wal"
COLUMNS=3

eww_cmd() {
    "$EWW" "$@"
}

# Open the window and start the watcher that closes it on a click outside.
open_picker() {
    eww_cmd open picker
    setsid -f "$(dirname "$0")/popup-watch.py" picker > /dev/null 2>&1
}

# True when the watcher closed the picker less than a second ago: the click
# that closed it was on the bar's own button, which must not reopen it.
just_closed() {
    local stamp now
    stamp="$(cat "$CACHE/eww-popups/picker-closed" 2> /dev/null)"
    now="$(date +%s%3N)"
    [[ "$stamp" =~ ^[0-9]+$ ]] && [ $((now - stamp)) -lt 1000 ]
}

current_mode() {
    case "$(cat "$WAL_CURRENT" 2> /dev/null)" in
        */walls/light/*) echo "light" ;;
        *)               echo "dark" ;;
    esac
}

# newest cached pywal scheme of a wallpaper id in a mode, empty if none
scheme_file() {
    local id="$1" mode="$2"
    ls -t "$SCHEMES"/*[-_]"${id}_"*"_${mode}_None_None_"*.json 2> /dev/null | head -1
}

thumbnail() {
    local mode="$1" id="$2" path="$3" out="$THUMBS/$1-$2.png"
    if [ ! -s "$out" ]; then
        mkdir -p "$THUMBS"
        convert "$path" -thumbnail 200x112^ -gravity center -extent 200x112 "$out" 2> /dev/null
    fi
    echo "$out"
}

# Fill the eww variables for a mode
fill() {
    local mode="$1" list items palettes id path scheme
    list="$("$THEMESEL" list "--$mode")"

    items="[]"
    palettes="{}"
    while IFS=$'\t' read -r id path current; do
        [ -n "$id" ] || continue
        items="$(jq -c --arg id "$id" --arg path "$path" --arg thumb "$(thumbnail "$mode" "$id" "$path")" \
            --argjson current "$current" '. + [{id: $id, path: $path, thumb: $thumb, current: $current}]' \
            <<< "$items")"
        scheme="$(scheme_file "$id" "$mode")"
        if [ -n "$scheme" ]; then
            palettes="$(jq -c --arg id "$id" --slurpfile s "$scheme" \
                '. + {($id): [$s[0].special.background, ($s[0].colors | .color1, .color2, .color3,
                               .color4, .color5, .color6, .color7)]}' <<< "$palettes")"
        fi
    done < <(jq -r '.[] | [.id, .path, .current] | @tsv' <<< "$list")

    eww_cmd update picker_mode="$mode" \
        picker_rows="$(jq -c "[range(0; length; $COLUMNS) as \$i | .[\$i:\$i + $COLUMNS]]" <<< "$items")" \
        picker_palettes="$palettes" \
        picker_current="$(jq -r '[.[] | select(.current)][0].id // ""' <<< "$items")" \
        picker_hover="" picker_delete_id="" picker_delete_path=""

    # missing palettes: compute them in the background, then refresh
    if [ "$(jq 'length' <<< "$items")" != "$(jq 'length' <<< "$palettes")" ]; then
        setsid -f "$0" palettes "$mode" > /dev/null 2>&1
    fi
}

palettes() {
    local mode="$1" name py light="False" lock="$CACHE/themesel/palettes.lock"
    mkdir -p "$CACHE/themesel"
    exec 9> "$lock"
    flock -n 9 || exit 0          # one run at a time
    py="$(sed -n '1s/^#!//p' "$(command -v wal)")"
    [ "$mode" = "light" ] && light="True"
    "$THEMESEL" list "--$mode" | jq -r '.[].path' | while read -r path; do
        name="$(basename "$path")"; name="${name%.*}"
        [ -n "$(scheme_file "${name#wallhaven-}" "$mode")" ] && continue
        # backend and saturation None as the wal command: the same cache file
        # "wal -i" (themesel apply) reuses
        "$py" -c 'import sys, pywal; pywal.colors.get(sys.argv[1], sys.argv[2] == "True", None, sat=None)' \
            "$path" "$light" > /dev/null 2>&1
    done
    # refresh the picker if it is still open on this mode
    if eww_cmd active-windows 2> /dev/null | grep -q '^picker:' \
        && [ "$(eww_cmd get picker_mode 2> /dev/null)" = "$mode" ]; then
        fill "$mode"
    fi
}

case "${1:-}" in
    open)
        fill "${2:-$(current_mode)}"
        open_picker
        ;;
    toggle)
        if eww_cmd active-windows 2> /dev/null | grep -q '^picker:'; then
            eww_cmd close picker
        elif ! just_closed; then
            fill "$(current_mode)"
            open_picker
        fi
        ;;
    mode)
        fill "${2:?mode dark|light}"
        ;;
    apply)
        eww_cmd close picker
        # detached: themesel reloads eww, which would kill a child of eww.
        # The short wait lets the picker finish closing, so it is not in the
        # crossfade's picture of the old desktop.
        setsid -f sh -c 'sleep 0.12; exec "$0" apply "$1"' "$THEMESEL" "${2:?wallpaper}" > /dev/null 2>&1
        ;;
    palettes)
        palettes "${2:?mode dark|light}"
        ;;
    delete)
        # detached: removing an icon theme can take longer than eww's 200 ms
        setsid -f "$0" delete-run "${2:?mode dark|light}" "${3:?wallpaper}" > /dev/null 2>&1
        ;;
    delete-run)
        mkdir -p "$CACHE/themesel"
        if ! "$THEMESEL" delete "--$2" "$3" > /dev/null 2> "$CACHE/themesel/delete.log"; then
            command -v notify-send > /dev/null \
                && notify-send -i dialog-error "Theme picker" "$(tail -1 "$CACHE/themesel/delete.log")"
        fi
        fill "$2"
        ;;
    add)
        eww_cmd close picker
        # detached: eww kills click commands after 200 ms
        setsid -f "$0" add-run "${2:?mode dark|light}" > /dev/null 2>&1
        ;;
    add-run)
        mode="${2:?mode dark|light}"
        mkdir -p "$CACHE/themesel"
        image="$("$(dirname "$0")/choose-image.py")" || { "$0" open "$mode"; exit 0; }
        if ! "$HOME/.dotfiles/bin/theme-fade" --spinner -- \
                "$THEMESEL" generate "--$mode" "$image" > /dev/null 2> "$CACHE/themesel/add.log"; then
            command -v notify-send > /dev/null \
                && notify-send -i dialog-error "Theme picker" "Could not add $(basename "$image"): $(tail -1 "$CACHE/themesel/add.log")"
        fi
        "$0" open "$mode"
        ;;
    *)
        sed -n '2,/^$/p' "$0" | sed 's/^# \{0,1\}//'
        exit 2
        ;;
esac
