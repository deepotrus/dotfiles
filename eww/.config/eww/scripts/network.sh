#!/bin/bash
# Network state for the eww bar (deflisten), from NetworkManager.
# Prints at start and after every "nmcli monitor" event:
#   {"type": "ethernet", "connected": true, "name": "Wired connection 1",
#    "ip": "10.1.0.5/24", "signal": 0}
# Only ethernet and wifi devices count (docker bridges, loopback, ... ignored);
# the first connected one wins. "signal" is the wifi strength (0-100).

print_state() {
    local type="none" name="" device="" ip="" signal=0 connected=false
    while IFS=: read -r dev_type dev_state dev_name dev_conn; do
        case "$dev_type" in ethernet|wifi) ;; *) continue ;; esac
        if [ "$dev_state" = "connected" ]; then
            type="$dev_type"; device="$dev_name"; name="$dev_conn"; connected=true
            break
        fi
        # remember a disconnected wifi/ethernet device for the icon
        [ "$type" = "none" ] && type="$dev_type"
    done < <(nmcli -t -f TYPE,STATE,DEVICE,CONNECTION device 2> /dev/null)

    if [ "$connected" = true ]; then
        ip="$(nmcli -g IP4.ADDRESS device show "$device" 2> /dev/null | head -1)"
        if [ "$type" = "wifi" ]; then
            signal="$(nmcli -t -f IN-USE,SIGNAL device wifi list ifname "$device" --rescan no 2> /dev/null \
                | sed -n 's/^\*://p' | head -1)"
        fi
    fi
    jq -cn --arg type "$type" --argjson connected "$connected" --arg name "$name" \
        --arg ip "$ip" --argjson signal "${signal:-0}" \
        '{type: $type, connected: $connected, name: $name, ip: $ip, signal: $signal}'
}

print_state
nmcli monitor 2> /dev/null | while read -r _line; do
    print_state || exit 0
done
