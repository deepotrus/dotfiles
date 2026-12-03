#!/bin/bash
# Bluetooth state for the eww bar (deflisten), from BlueZ.
# Prints at start and after BlueZ signals (power, connections):
#   {"present": true, "powered": true, "connected": ["Mpow H17"]}
# "present" is false when there is no adapter (receiver unplugged).
# Click in the bar opens blueman-manager.

last=""

print_state() {
    local present=false powered=false names="[]" show
    show="$(bluetoothctl show 2> /dev/null)"
    if [ -n "$show" ] && ! grep -q 'No default controller' <<< "$show"; then
        present=true
        grep -q 'Powered: yes' <<< "$show" && powered=true
        names="$(bluetoothctl devices Connected 2> /dev/null \
            | sed -n 's/^Device [0-9A-F:]* //p' | jq -R . | jq -cs .)"
    fi
    local out
    out="$(jq -cn --argjson present "$present" --argjson powered "$powered" \
        --argjson connected "$names" \
        '{present: $present, powered: $powered, connected: $connected}')"
    if [ "$out" != "$last" ]; then
        last="$out"
        echo "$out"
    fi
}

print_state
# gdbus monitor needs no privileges (it only subscribes to org.bluez signals).
# Signals come in bursts (RSSI while scanning): wait until 0.3 s of silence.
gdbus monitor --system --dest org.bluez 2> /dev/null | while read -r _line; do
    while read -r -t 0.3 _more; do :; done
    print_state || exit 0
done
