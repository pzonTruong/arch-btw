#!/usr/bin/env bash
set -euo pipefail

theme="${XDG_CONFIG_HOME:-$HOME/.config}/rofi/alt-tab.rasi"
windows=$(hyprctl -j clients | jq -c '[.[] | select(.mapped and (.hidden | not))] | sort_by(.focusHistoryID)')
if [[ "$windows" == '[]' ]]; then
    exit 0
fi

if ! index=$(jq -r '.[] | (.title | select(length > 0)) // .class // "Untitled window" | gsub("[[:cntrl:]]"; " ")' <<< "$windows" |
    /usr/bin/rofi -no-config -dmenu -i -no-custom -format i -theme "$theme" \
        -pid "${XDG_RUNTIME_DIR:?}/rofi-pastel-windows.pid"); then
    exit 0
fi
[[ "$index" =~ ^[0-9]+$ ]] || exit 1
address=$(jq -er --argjson index "$index" '.[$index].address' <<< "$windows")
[[ "$address" =~ ^0x[[:xdigit:]]+$ ]] || exit 1
hyprctl dispatch "hl.dsp.focus({ window = \"address:$address\" })" >/dev/null
