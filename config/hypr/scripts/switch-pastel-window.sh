#!/usr/bin/env bash
set -euo pipefail

theme="${XDG_CONFIG_HOME:-$HOME/.config}/rofi/alt-tab.rasi"
windows=$(hyprctl -j clients | jq -c '[.[] | select(.mapped and (.hidden | not))] | sort_by(.focusHistoryID)')
if [[ "$windows" == '[]' ]]; then
    exit 0
fi
initial_row=$(jq 'if length > 1 then 1 else 0 end' <<< "$windows")

if ! index=$(jq -r '.[] | (.title | select(length > 0)) // .class // "Untitled window" | gsub("[[:cntrl:]]"; " ")' <<< "$windows" |
    /usr/bin/rofi -no-config -dmenu -i -no-custom -format i -theme "$theme" \
        -global-kb -selected-row "$initial_row" -kb-element-next 'Tab,Alt+Tab' \
        -pid "${XDG_RUNTIME_DIR:?}/rofi-pastel-windows.pid"); then
    exit 0
fi
[[ "$index" =~ ^[0-9]+$ ]] || exit 1
address=$(jq -er --argjson index "$index" '.[$index].address' <<< "$windows")
[[ "$address" =~ ^0x[[:xdigit:]]+$ ]] || exit 1
hyprctl dispatch "hl.dsp.focus({ window = \"address:$address\" })" >/dev/null
