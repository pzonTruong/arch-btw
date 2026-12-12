#!/usr/bin/env python3
"""Set and manage one-shot Waybar clock alerts using systemd user timers."""

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import fcntl
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from uuid import uuid4


PREFIX = "arch-btw-clock"
UNIT = re.compile(rf"{PREFIX}-(timer|alarm)-(\d+)-([a-f0-9]+)\.timer")
SOUND = Path("/usr/share/sounds/freedesktop/stereo/alarm-clock-elapsed.oga")


def notify(title, body, urgency="normal"):
    subprocess.run(["notify-send", "-a", "Waybar Clock", "-u", urgency, title, body], check=False)


def ring(kind, scheduled, alert_id=None, deadline=None):
    with edit_state() as state:
        alerts = state["alerts"]
        if alert_id is not None:
            item = alerts.get(alert_id)
            if item is None or item["deadline"] != int(deadline):
                return
            del alerts[alert_id]
        else:
            # Older timers pass only the alert type and formatted time.
            for key, item in list(alerts.items()):
                if (item.get("legacy") and item["kind"] == kind and item["deadline"]
                        and local_time(item["deadline"]) == scheduled):
                    del alerts[key]
                    break
    try:
        notify("Alarm" if kind == "alarm" else "Countdown finished", scheduled, "critical")
    finally:
        if SOUND.is_file():
            subprocess.run(["pw-play", str(SOUND)], check=False, timeout=8)


def duration_seconds(value):
    value = value.lower().replace(" ", "")
    match = re.fullmatch(r"(?:(\d{1,4})h)?(?:(\d{1,4})m)?(?:(\d{1,4})s)?", value)
    if re.fullmatch(r"\d{1,4}", value):
        seconds = int(value) * 60
    elif match and any(match.groups()):
        hours, minutes, seconds = (int(part or 0) for part in match.groups())
        seconds += hours * 3600 + minutes * 60
    else:
        seconds = 0
    if not 0 < seconds <= 604800:
        raise ValueError("Enter a countdown between 1 second and 7 days.")
    return seconds


def next_alarm(value):
    match = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", value)
    if match is None:
        raise ValueError("Use 24-hour time, for example 07:30 or 18:45.")
    now = datetime.now()
    hour, minute = map(int, match.groups())
    alarm = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if alarm <= now:
        alarm += timedelta(days=1)
    return int(alarm.timestamp())


def local_time(timestamp):
    return datetime.fromtimestamp(timestamp).strftime("%a %d %b, %H:%M:%S")


def unit_name(alert_id, kind, timestamp):
    return f"{PREFIX}-{kind}-{timestamp}-{alert_id}"


def start_timer(alert_id, kind, timestamp):
    name = unit_name(alert_id, kind, timestamp)
    calendar = datetime.fromtimestamp(timestamp, timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    when = local_time(timestamp)
    subprocess.run([
        "systemd-run", "--user", "--quiet", "--collect", f"--unit={name}",
        f"--on-calendar={calendar}", "--timer-property=AccuracySec=1s",
        sys.executable, str(Path(__file__).resolve()), "--ring", kind, when, alert_id, str(timestamp),
    ], check=True, capture_output=True, text=True)


def existing_alerts():
    result = subprocess.run([
        "systemctl", "--user", "list-units", "--type=timer", "--state=waiting",
        "--no-legend", "--no-pager", "--plain", "--full", f"{PREFIX}-*.timer",
    ], capture_output=True, text=True, check=True)
    alerts = {}
    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        unit = line.split()[0]
        if match := UNIT.fullmatch(unit):
            kind, timestamp, alert_id = match.groups()
            alerts[alert_id] = {"kind": kind, "deadline": int(timestamp), "remaining": None, "legacy": True}
    return alerts


def state_path():
    return Path(os.environ["XDG_RUNTIME_DIR"]) / "arch-btw-clock" / "alerts.json"


def read_state():
    return json.loads(state_path().read_text())


@contextmanager
def edit_state():
    path = state_path()
    path.parent.mkdir(mode=0o700, exist_ok=True)
    with path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        original = path.read_text() if path.exists() else None
        state = json.loads(original) if original is not None else {
            "alerts": existing_alerts(), "selected": None,
        }
        yield state
        updated = json.dumps(state)
        if updated != original:
            temporary = path.with_suffix(".tmp")
            temporary.write_text(updated)
            temporary.replace(path)


def schedule(kind, timestamp):
    alert_id = uuid4().hex[:8]
    with edit_state() as state:
        start_timer(alert_id, kind, timestamp)
        state["alerts"][alert_id] = {"kind": kind, "deadline": timestamp, "remaining": None}
        state["selected"] = alert_id
    notify("Alarm set" if kind == "alarm" else "Countdown started", local_time(timestamp))


def displayed_alert(state):
    alerts = state["alerts"]
    if state["selected"] in alerts:
        return state["selected"]
    return min(alerts, key=lambda key: alerts[key]["deadline"] or math.inf, default=None)


def change_alert(action, alert_id=None):
    with edit_state() as state:
        alerts = state["alerts"]
        alert_id = alert_id or displayed_alert(state)
        if alert_id not in alerts:
            return
        alert = alerts[alert_id]
        kind, deadline = alert["kind"], alert["deadline"]
        if action == "toggle" and kind != "timer":
            return
        if deadline is not None:
            subprocess.run([
                "systemctl", "--user", "stop", unit_name(alert_id, kind, deadline) + ".timer",
            ], check=True, capture_output=True, text=True)
        if action == "cancel":
            del alerts[alert_id]
        elif deadline is not None:
            alert["remaining"] = max(1, math.ceil(deadline - time.time()))
            alert["deadline"] = None
        else:
            timestamp = math.ceil(time.time() + alert["remaining"])
            start_timer(alert_id, kind, timestamp)
            alert.update(deadline=timestamp, remaining=None)
            alert.pop("legacy", None)


def time_left(alert):
    if alert["deadline"] is None:
        return alert["remaining"]
    return max(0, math.ceil(alert["deadline"] - time.time()))


def clock_digits(seconds):
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    return f"{hours}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes:02d}:{seconds:02d}"


def widget_output(widget, state):
    alert = state["alerts"].get(displayed_alert(state))
    if alert is None:
        return {"text": ""}
    paused = alert["deadline"] is None
    if widget == "pause":
        if alert["kind"] == "alarm":
            return {"text": ""}
        return {"text": "󰐊" if paused else "󰏤", "tooltip": "Resume countdown" if paused else "Pause countdown"}
    if widget == "cancel":
        return {"text": "×", "tooltip": "Cancel alarm" if alert["kind"] == "alarm" else "Cancel countdown"}
    remaining = clock_digits(time_left(alert))
    if alert["kind"] == "alarm":
        when = datetime.fromtimestamp(alert["deadline"]).strftime("%H:%M")
        return {"text": f"Alarm {when} · {remaining}", "class": "alarm", "tooltip": "Time until alarm · Click to manage alerts"}
    return {
        "text": f"{remaining} paused" if paused else remaining,
        "class": "paused" if paused else "countdown",
        "tooltip": "Paused countdown · Click to manage alerts" if paused else "Countdown · Click to manage alerts",
    }


def watch_widget(widget):
    from gi.repository import Gio, GLib

    path = state_path()
    if not path.exists():
        with edit_state():
            pass
    directory = Gio.File.new_for_path(str(path.parent))
    monitor = directory.monitor_directory(Gio.FileMonitorFlags.WATCH_MOVES, None)
    state = read_state()
    previous = None
    ticking = None

    def render():
        nonlocal previous, ticking
        output = widget_output(widget, state)
        if output != previous:
            print(json.dumps(output, ensure_ascii=False), flush=True)
            previous = output
        alert = state["alerts"].get(displayed_alert(state))
        if widget == "status" and alert and alert["deadline"] is not None:
            return GLib.SOURCE_CONTINUE
        ticking = None
        return GLib.SOURCE_REMOVE

    def refresh(*_args):
        nonlocal state, ticking
        state = read_state()
        # Remove the old tick source before rendering a new alert.
        if ticking is not None:
            GLib.source_remove(ticking)
            ticking = None
        if render():
            ticking = GLib.timeout_add_seconds(1, render)

    monitor.connect("changed", refresh)
    refresh()
    GLib.MainLoop().run()


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--ring"]:
            ring(*sys.argv[2:])
        elif sys.argv[1:2] == ["--watch"]:
            watch_widget(sys.argv[2])
        elif sys.argv[1:] in (["--toggle"], ["--cancel"]):
            change_alert(sys.argv[1][2:])
        else:
            from clock_popup import open_clock_popup

            open_clock_popup(sys.modules[__name__], alarm=sys.argv[1:] == ["--alarm"])
    except subprocess.CalledProcessError as error:
        notify("Clock tools", (error.stderr or "").strip() or "Unable to complete the clock action.", "critical")
