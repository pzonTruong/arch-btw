"""Deliver due calendar reminders from the systemd user timer."""

from datetime import datetime
from html import escape
import subprocess
import sys

from calendar_events import Events, calendar_path


def send_due(events, now, notify):
    failures = False
    for event_id, start, title in list(events.pending_reminders(now)):
        try:
            notify(title, start)
        except (OSError, subprocess.SubprocessError) as error:
            print(f"Calendar reminder could not be delivered: {error}", file=sys.stderr)
            failures = True
        else:
            events.mark_reminder_sent(event_id, start.date())
    return not failures


def notify(title, start):
    subprocess.run([
        "notify-send", "--app-name=Calendar", "--icon=appointment-soon-symbolic",
        "Calendar reminder", f"{escape(title)}\nStarts {start:%a %d %b at %H:%M}",
    ], check=True, timeout=5)


if __name__ == "__main__":
    database = calendar_path()
    if database.is_file():
        raise SystemExit(0 if send_due(Events(database), datetime.now(), notify) else 1)
