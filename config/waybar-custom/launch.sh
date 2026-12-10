#!/usr/bin/env bash

CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}/waybar-custom"
CACHE="${XDG_CACHE_HOME:-$HOME/.cache}"
mkdir -p "$CACHE"
LOG="$CACHE/arch-btw-waybar.log"

pkill -x waybar || true

sleep 0.5

nohup waybar \
    -c "$CONFIG/config.jsonc" \
    -s "$CONFIG/style.css" \
    > "$LOG" 2>&1 < /dev/null &

disown
