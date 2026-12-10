
#!/usr/bin/env bash

set -euo pipefail

DESKTOP=99

STATE="${XDG_RUNTIME_DIR}/hypr-desktop-${HYPRLAND_INSTANCE_SIGNATURE}"

CURRENT=$(hyprctl -j activeworkspace | jq -r '.id')

if [[ "$CURRENT" == "$DESKTOP" ]]; then
    # Restore previous workspace
    if [[ -f "$STATE" ]]; then
        PREVIOUS=$(cat "$STATE")
    else
        PREVIOUS=1
    fi

    [[ "$PREVIOUS" =~ ^-?[0-9]+$ ]] || PREVIOUS=1
    hyprctl dispatch "hl.dsp.focus({ workspace = $PREVIOUS })"
else
    # Save current workspace
    echo "$CURRENT" > "$STATE"

    # Switch to empty desktop workspace
    hyprctl dispatch "hl.dsp.focus({ workspace = $DESKTOP })"
fi
