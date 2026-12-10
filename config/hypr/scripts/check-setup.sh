#!/usr/bin/env bash
set -u

missing=0
for binary in hyprctl waybar rofi hyprpaper ghostty dolphin +    fcitx5 fcitx5-remote swaync-client playerctl jq grim slurp wl-copy wpctl; do
    if ! command -v "$binary" >/dev/null; then
        printf 'Missing: %s\n' "$binary"
        missing=1
    fi
done

if ! command -v l1p0-menus >/dev/null; then
    printf '%s\n' 'L1p0-Menus is optional. Network and Bluetooth use the standard tools.'
fi

if ((missing == 0)); then
    printf '%s\n' 'Desktop commands are available.'
fi
if command -v hyprctl >/dev/null; then
    printf '\n%s\n' 'Hyprland config errors (empty means none)'
    hyprctl configerrors
fi
if [[ -t 0 ]]; then
    read -r -p 'Press Enter to close. ' || true
fi
exit "$missing"
