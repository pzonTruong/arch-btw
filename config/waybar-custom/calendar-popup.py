#!/usr/bin/env python3
"""Waybar calendar and local events."""

from calendar import monthrange
from datetime import date
import os
from pathlib import Path
import re
import sqlite3

from popup_window import CALENDAR_APP_ID, CLOCK_APP_ID, GLib, Gtk, Pango, PopupApplication, PopupWindow


def event_time(value):
    value = value.strip()
    if not value:
        return ""
    if not re.fullmatch(r"(?:[01]?\d|2[0-3]):[0-5]\d", value):
        raise ValueError("Enter a time like 09:30, or leave it blank.")
    return value.zfill(5)


class Events:
    def __init__(self, path):
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        with self.db:
            self.db.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY,
                    day TEXT NOT NULL,
                    time TEXT NOT NULL,
                    title TEXT NOT NULL
                )
            """)
            self.db.execute("CREATE INDEX IF NOT EXISTS events_by_day ON events(day)")

    def add(self, day, time, title):
        with self.db:
            self.db.execute(
                "INSERT INTO events (day, time, title) VALUES (?, ?, ?)",
                (day.isoformat(), event_time(time), title),
            )

    def remove(self, event_id):
        with self.db:
            self.db.execute("DELETE FROM events WHERE id = ?", (event_id,))

    def on(self, day):
        return self.db.execute(
            "SELECT id, time, title FROM events WHERE day = ? ORDER BY time, id",
            (day.isoformat(),),
        ).fetchall()

    def days_in_month(self, day):
        last = monthrange(day.year, day.month)[1]
        rows = self.db.execute(
            "SELECT DISTINCT day FROM events WHERE day BETWEEN ? AND ?",
            (day.replace(day=1).isoformat(), day.replace(day=last).isoformat()),
        )
        return [date.fromisoformat(value).day for (value,) in rows]


class CalendarWindow(PopupWindow):
    def __init__(self, app, events):
        super().__init__(app, "Calendar", "arch-btw-calendar")
        self.events = events
        content = self.content

        header = Gtk.Box(spacing=7)
        heading = Gtk.Label(label="Calendar", xalign=0, hexpand=True)
        heading.add_css_class("popup-title")
        today = Gtk.Button(label="Today", tooltip_text="Show today's events")
        today.connect("clicked", lambda *_: self.calendar.set_date(GLib.DateTime.new_now_local()))
        close = Gtk.Button(label="×", tooltip_text="Close calendar")
        close.connect("clicked", lambda *_: self.close())
        for child in (heading, today, close):
            header.append(child)
        content.append(header)

        self.calendar = Gtk.Calendar()
        self.calendar.set_hexpand(True)
        self.calendar.connect("notify::date", self.on_date_changed)
        content.append(self.calendar)

        self.selection = Gtk.Label(xalign=0)
        self.selection.add_css_class("calendar-selection")
        content.append(self.selection)

        self.rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        scroller = Gtk.ScrolledWindow(
            hscrollbar_policy=Gtk.PolicyType.NEVER,
            propagate_natural_height=True,
            max_content_height=156,
        )
        scroller.set_child(self.rows)
        content.append(scroller)

        self.name = Gtk.Entry(placeholder_text="Event name", max_length=120, hexpand=True)
        self.time = Gtk.Entry(placeholder_text="HH:MM", max_length=5, width_chars=7, tooltip_text="Optional 24-hour time")
        self.add_button = Gtk.Button(label="Add event", sensitive=False)
        self.add_button.add_css_class("popup-add")
        self.name.connect("changed", lambda entry: self.add_button.set_sensitive(bool(entry.get_text().strip())))
        self.name.connect("activate", self.add_event)
        self.time.connect("activate", self.add_event)
        self.add_button.connect("clicked", self.add_event)
        form = Gtk.Box(spacing=7)
        for child in (self.name, self.time, self.add_button):
            form.append(child)
        content.append(form)
        self.error = Gtk.Label(xalign=0, wrap=True, visible=False)
        self.error.add_css_class("popup-error")
        content.append(self.error)
        self.refresh()

    def selected_day(self):
        selected = self.calendar.get_date()
        return date(selected.get_year(), selected.get_month(), selected.get_day_of_month())

    def on_date_changed(self, *_args):
        self.error.set_visible(False)
        self.refresh()

    def refresh(self):
        day = self.selected_day()
        self.calendar.clear_marks()
        for marked in self.events.days_in_month(day):
            self.calendar.mark_day(marked)
        self.selection.set_label(day.strftime("%A, %d %B %Y"))
        while child := self.rows.get_first_child():
            self.rows.remove(child)
        events = self.events.on(day)
        if not events:
            empty = Gtk.Label(label="No events", xalign=0)
            empty.add_css_class("popup-muted")
            self.rows.append(empty)
        for event_id, time, title in events:
            row = Gtk.Box(spacing=9)
            row.add_css_class("calendar-event")
            when = Gtk.Label(label=time or "All day", xalign=0, width_chars=6)
            when.add_css_class("calendar-event-time")
            name = Gtk.Label(label=title, xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)
            name.set_tooltip_text(title)
            remove = Gtk.Button(label="×", tooltip_text=f"Delete {title}")
            remove.connect("clicked", self.remove_event, event_id)
            for child in (when, name, remove):
                row.append(child)
            self.rows.append(row)

    def show_error(self, message):
        self.error.set_label(message)
        self.error.set_visible(True)

    def add_event(self, *_args):
        title = self.name.get_text().strip()
        if not title:
            self.name.grab_focus()
            return
        try:
            self.events.add(self.selected_day(), self.time.get_text(), title)
        except ValueError as error:
            self.show_error(str(error))
            self.time.grab_focus()
            return
        except sqlite3.Error:
            self.show_error("Could not save the event.")
            return
        self.name.set_text("")
        self.time.set_text("")
        self.error.set_visible(False)
        self.refresh()
        self.name.grab_focus()

    def remove_event(self, _button, event_id):
        try:
            self.events.remove(event_id)
        except sqlite3.Error:
            self.show_error("Could not delete the event.")
            return
        self.error.set_visible(False)
        self.refresh()


class CalendarApp(PopupApplication):
    def __init__(self):
        super().__init__(CALENDAR_APP_ID, CLOCK_APP_ID)

    def build_window(self):
        data_dir = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
        return CalendarWindow(self, Events(data_dir / "arch-btw/calendar.sqlite3"))


if __name__ == "__main__":
    raise SystemExit(CalendarApp().run())
