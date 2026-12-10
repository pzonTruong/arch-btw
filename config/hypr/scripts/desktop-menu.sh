#!/usr/bin/env bash
set -euo pipefail

case "${1:-}" in
    network|bluetooth|battery) menu=$1 ;;
    *) exit 2 ;;
esac

if command -v l1p0-menus >/dev/null; then
    popup=$menu
    if [[ "$popup" == bluetooth ]]; then popup=network; fi
    if l1p0-menus --toggle "$popup"; then exit 0; fi
fi

case "$menu" in
    network) exec nm-connection-editor ;;
    bluetooth) exec blueman-manager ;;
    battery)
        percentage=$(upower -i /org/freedesktop/UPower/devices/DisplayDevice |
            awk '$1 == "percentage:" {print $2}')
        exec notify-send "Battery" "${percentage:-Battery status unavailable}"
        ;;
esac
