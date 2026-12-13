"""Show the current title only while playerctld reports active playback."""

from html import escape
import json
from time import sleep

from gi.repository import Gio, GLib


PLAYER = "org.mpris.MediaPlayer2.Player"


def timestamp(microseconds):
    minutes, seconds = divmod(max(0, microseconds) // 1_000_000, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{seconds:02}" if hours else f"{minutes}:{seconds:02}"


def media_status(properties):
    metadata = properties.get("Metadata", {})
    title = metadata.get("xesam:title", "").strip()
    if properties.get("PlaybackStatus") != "Playing" or not title:
        return {"text": "", "tooltip": ""}

    tooltip = [escape(title)]
    artists = [escape(artist) for artist in metadata.get("xesam:artist", []) if artist]
    if artists:
        tooltip.append(", ".join(artists))
    if "Position" in properties and "mpris:length" in metadata:
        tooltip.append(f"{timestamp(properties['Position'])} / {timestamp(metadata['mpris:length'])}")
    return {"text": escape(title), "tooltip": "\n".join(tooltip)}


def main():
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    previous = None
    while True:
        try:
            properties, = bus.call_sync(
                "org.mpris.MediaPlayer2.playerctld", "/org/mpris/MediaPlayer2",
                "org.freedesktop.DBus.Properties", "GetAll", GLib.Variant("(s)", (PLAYER,)),
                GLib.VariantType.new("(a{sv})"), Gio.DBusCallFlags.NONE, 800, None,
            ).unpack()
        except GLib.Error:
            properties = {}

        status = media_status(properties)
        if status != previous:
            print(json.dumps(status), flush=True)
            previous = status
        sleep(1)


if __name__ == "__main__":
    main()
