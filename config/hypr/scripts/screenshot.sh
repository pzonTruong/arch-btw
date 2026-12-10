
#!/usr/bin/env bash

set -euo pipefail

DIR="$HOME/Pictures/Screenshots"
FILE="$DIR/Screenshot_$(date +'%Y-%m-%d_%H-%M-%S_%N').png"

mkdir -p "$DIR"

case "${1:-region}" in
    region)
        # Select a specific area
        REGION=$(slurp) || exit 0
        [[ -n "$REGION" ]] || exit 0
        grim -g "$REGION" "$FILE"
        ;;

    fullscreen)
        # Capture all screens
        grim "$FILE"
        ;;

    monitor)
        # Capture the currently focused monitor
        MONITOR=$(hyprctl -j monitors | jq -er \
            '.[] | select(.focused == true) | .name')
        grim -o "$MONITOR" "$FILE"
        ;;

    *)
        echo "Usage: $0 {region|fullscreen|monitor}"
        exit 1
        ;;
esac

# Copy screenshot to clipboard
wl-copy --type image/png < "$FILE"

# Show notification
notify-send \
    -a "Screenshot" \
    -i "$FILE" \
    "Screenshot captured" \
    "Saved and copied to clipboard" || true
