#!/usr/bin/env bash
set -euo pipefail

theme="${XDG_CONFIG_HOME:-$HOME/.config}/rofi/super-r.rasi"
pid_file="${XDG_RUNTIME_DIR:?}/rofi-pastel-search.pid"

if [[ -s "$pid_file" ]]; then
    IFS= read -r pid < "$pid_file" || true
    if [[ "$pid" =~ ^[0-9]+$ ]] &&
        [[ "$(readlink "/proc/$pid/exe" 2>/dev/null)" == "$(readlink -f /usr/bin/rofi)" ]] &&
        grep -zFxq -- "$theme" "/proc/$pid/cmdline" 2>/dev/null; then
        kill -TERM "$pid"
        exit 0
    fi
fi

exec /usr/bin/rofi -no-config -show drun -show-icons -pid "$pid_file" -theme "$theme"
