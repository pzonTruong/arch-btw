#!/usr/bin/env bash

state=$(fcitx5-remote 2>/dev/null)

if [[ "$state" != "2" ]]; then
    echo "EN"
    exit
fi

case "$(fcitx5-remote -n)" in
    unikey)
        echo "VI"
        ;;
    pinyin)
        echo "中"
        ;;
    *)
        echo "EN"
        ;;
esac
