"""Local calendar events, recurrence rules, and reminder delivery history."""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, datetime, timedelta
import os
from pathlib import Path
import re
import sqlite3


REMINDER_LIMITS = {
    "minutes": 10080,
    "hours": 168,
    "days": 365,
    "weeks": 52,
    "months": 12,
    "years": 1,
}
REMINDER_ABBREVIATIONS = {
    "minutes": "min", "hours": "hr", "days": "day", "weeks": "wk", "months": "mo", "years": "yr",
}
REPEAT_LABELS = {
    "once": "Does not repeat",
    "daily": "Daily",
    "weekly": "Weekly",
    "monthly": "Monthly",
    "yearly": "Yearly",
}


def calendar_path():
    data_dir = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    return data_dir / "arch-btw/calendar.sqlite3"


def event_time(value):
    value = value.strip()
    if not value:
        return ""
    if not re.fullmatch(r"(?:[01]?\d|2[0-3]):[0-5]\d", value):
        raise ValueError("Enter a time like 09:30, or leave it blank.")
    return value.zfill(5)


def month_index(day):
    return (day.year - 1) * 12 + day.month - 1


def date_in_month(index, day_of_month):
    year, month = divmod(index, 12)
    year += 1
    month += 1
    return date(year, month, min(day_of_month, monthrange(year, month)[1]))


def occurrences(anchor, repeat, first, last):
    if repeat == "once":
        if first <= anchor <= last:
            yield anchor
        return

    first = max(anchor, first)
    if repeat in ("daily", "weekly"):
        step = 1 if repeat == "daily" else 7
        first_offset = (first - anchor).days
        first_offset += -first_offset % step
        for offset in range(first_offset, (last - anchor).days + 1, step):
            yield anchor + timedelta(days=offset)
        return

    step = 1 if repeat == "monthly" else 12
    base = month_index(anchor)
    first_offset = month_index(first) - base
    first_offset += -first_offset % step
    for offset in range(first_offset, month_index(last) - base + 1, step):
        day = date_in_month(base + offset, anchor.day)
        if first <= day <= last:
            yield day


@dataclass(frozen=True)
class Reminder:
    value: int = 15
    unit: str = "minutes"

    def due(self, start):
        if self.unit in ("months", "years"):
            months = self.value * (12 if self.unit == "years" else 1)
            target = date_in_month(month_index(start) - months, start.day)
            return datetime.combine(target, start.time())
        return start - timedelta(**{self.unit: self.value})

    def latest_event_day(self, day):
        # Month lengths vary, so use an upper bound for finding candidates.
        days = 31 * self.value if self.unit == "months" else 366 * self.value
        lookahead = timedelta(days=days) if self.unit in ("months", "years") else timedelta(**{self.unit: self.value})
        return date.fromordinal(min(date.max.toordinal(), day.toordinal() + lookahead.days + 1))

    def label(self):
        return f"{self.value} {REMINDER_ABBREVIATIONS[self.unit]}"

    def description(self):
        unit = self.unit if self.value != 1 else self.unit[:-1]
        return f"{self.value} {unit} before"


@dataclass(frozen=True)
class Event:
    id: int
    day: date
    time: str
    title: str
    repeat: str
    reminder: Reminder | None
    reminder_since: str | None

    def start(self, day):
        return datetime.fromisoformat(f"{day.isoformat()}T{self.time}")


def validate_settings(day, time, repeat, reminder, now):
    if reminder is None:
        return
    if not time:
        raise ValueError("Add a start time before setting a reminder.")
    if not 1 <= reminder.value <= REMINDER_LIMITS.get(reminder.unit, 0):
        raise ValueError("Choose a valid reminder lead time.")
    if repeat == "once":
        start = datetime.fromisoformat(f"{day.isoformat()}T{time}")
        if start <= now or reminder.due(start) <= now:
            raise ValueError("That reminder time has passed. Change the lead time or turn off the reminder.")


class Events:
    def __init__(self, path):
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys = ON")
        if "reminder_since" not in self.columns():
            self.migrate()

    def columns(self):
        return {row[1] for row in self.db.execute("PRAGMA table_info(events)")}

    def migrate(self):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY, day TEXT NOT NULL, time TEXT NOT NULL, title TEXT NOT NULL
                )
            """)
            columns = self.columns()
            if "reminder_since" in columns:
                return
            self.db.execute("ALTER TABLE events ADD COLUMN repeat_rule TEXT NOT NULL DEFAULT 'once'")
            self.db.execute("ALTER TABLE events ADD COLUMN reminder_value INTEGER")
            self.db.execute("ALTER TABLE events ADD COLUMN reminder_unit TEXT")
            self.db.execute("ALTER TABLE events ADD COLUMN reminder_since TEXT")
            self.db.execute("CREATE INDEX IF NOT EXISTS events_by_day ON events(day)")
            self.db.execute("""
                CREATE TABLE sent_reminders (
                    event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
                    day TEXT NOT NULL,
                    PRIMARY KEY (event_id, day)
                ) WITHOUT ROWID
            """)
            if "reminder_minutes" in columns:
                self.db.execute("""
                    UPDATE events SET reminder_value = reminder_minutes, reminder_unit = 'minutes'
                    WHERE reminder_minutes IS NOT NULL
                """)
            if "reminder_sent" in columns:
                self.db.execute("INSERT INTO sent_reminders SELECT id, day FROM events WHERE reminder_sent = 1")

    def add(self, day, time, title, reminder=None, repeat="once"):
        time = event_time(time)
        now = datetime.now()
        self.validate_repeat(repeat)
        validate_settings(day, time, repeat, reminder, now)
        with self.db:
            self.db.execute("""
                INSERT INTO events (day, time, title, repeat_rule, reminder_value, reminder_unit, reminder_since)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (day.isoformat(), time, title, repeat, *self.reminder_settings(reminder, now.isoformat())))

    def remove(self, event_id):
        with self.db:
            self.db.execute("DELETE FROM events WHERE id = ?", (event_id,))

    def validate_repeat(self, repeat):
        if repeat not in REPEAT_LABELS:
            raise ValueError("Choose how often the event repeats.")

    def reminder_settings(self, reminder, since):
        if reminder is None:
            return None, None, None
        return reminder.value, reminder.unit, since

    def update(self, event_id, day, time, title, repeat, reminder):
        title = title.strip()
        if not title:
            raise ValueError("Enter an event name.")
        time = event_time(time)
        self.validate_repeat(repeat)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            event = next(self.select("id = ?", (event_id,)), None)
            if event is None:
                raise ValueError("This event was removed.")
            now = datetime.now()
            moved = (day, time) != (event.day, event.time)
            since = event.reminder_since
            if moved or event.reminder != reminder:
                validate_settings(day, time, repeat, reminder, now)
                since = now.isoformat()
            elif repeat != event.repeat and repeat != "once":
                # Newly added occurrences should get future reminders only.
                since = now.isoformat()
            if moved:
                self.db.execute("DELETE FROM sent_reminders WHERE event_id = ? AND day >= ?",
                                (event_id, now.date().isoformat()))
            self.db.execute("""
                UPDATE events SET day = ?, time = ?, title = ?, repeat_rule = ?,
                                  reminder_value = ?, reminder_unit = ?, reminder_since = ?
                WHERE id = ?
            """, (day.isoformat(), time, title, repeat, *self.reminder_settings(reminder, since), event_id))

    def select(self, condition, parameters):
        rows = self.db.execute(f"""
            SELECT id, day, time, title, repeat_rule, reminder_value, reminder_unit, reminder_since
            FROM events WHERE {condition} ORDER BY time, id
        """, parameters)
        for event_id, day, time, title, repeat, value, unit, since in rows:
            reminder = Reminder(value, unit) if value is not None else None
            yield Event(event_id, date.fromisoformat(day), time, title, repeat, reminder, since)

    def between(self, first, last):
        return self.select("day <= ? AND (day >= ? OR repeat_rule <> 'once')",
                           (last.isoformat(), first.isoformat()))

    def on(self, day):
        return [event for event in self.between(day, day)
                if next(occurrences(event.day, event.repeat, day, day), None)]

    def days_in_month(self, day):
        first = day.replace(day=1)
        last = day.replace(day=monthrange(day.year, day.month)[1])
        return sorted({occurrence.day for event in self.between(first, last)
                       for occurrence in occurrences(event.day, event.repeat, first, last)})

    def pending_reminders(self, now):
        first = now.date()
        recent = self.select("reminder_value IS NOT NULL AND (day >= ? OR repeat_rule <> 'once')",
                             (first.isoformat(),))
        sent = set(self.db.execute("SELECT event_id, day FROM sent_reminders WHERE day >= ?", (first.isoformat(),)))
        for event in recent:
            reminder = event.reminder
            since = datetime.fromisoformat(event.reminder_since) if event.reminder_since else datetime.min
            for day in occurrences(event.day, event.repeat, first, reminder.latest_event_day(first)):
                start = event.start(day)
                if start <= now or (event.id, day.isoformat()) in sent:
                    continue
                due = reminder.due(start)
                if since <= due <= now:
                    yield event.id, start, event.title

    def mark_reminder_sent(self, event_id, day):
        with self.db:
            self.db.execute("""
                INSERT OR IGNORE INTO sent_reminders (event_id, day)
                SELECT id, ? FROM events WHERE id = ?
            """, (day.isoformat(), event_id))
