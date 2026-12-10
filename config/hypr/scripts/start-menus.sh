#!/usr/bin/env bash

command -v l1p0-menus >/dev/null || exit 0

mkdir -p "$HOME/.cache"

if pgrep -f '^(/usr/bin/python[^ ]* )?/usr/bin/l1p0-menus --daemon$' >/dev/null; then
    exit 0
fi

exec /usr/bin/l1p0-menus --daemon \
    >> "$HOME/.cache/l1p0-menus.log" 2>&1
