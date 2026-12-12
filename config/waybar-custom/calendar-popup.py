#!/usr/bin/env python3
"""Waybar calendar and local events."""

from datetime import date
import sqlite3
import subprocess

from calendar_events import REMINDER_LIMITS, REPEAT_LABELS, Events, Reminder, calendar_path
from popup_window import CALENDAR_APP_ID, CLOCK_APP_ID, GLib, Gtk, Pango, PopupApplication, PopupWindow


def enable_reminders():
    subprocess.run([
        "systemctl", "--user", "enable", "--now", "--quiet", "arch-btw-calendar-reminders.timer",
    ], check=True, capture_output=True, text=True, timeout=5)


def repeat_picker(repeat="once"):
    picker = Gtk.DropDown.new_from_strings(list(REPEAT_LABELS.values()))
    picker.set_selected(list(REPEAT_LABELS).index(repeat))
    picker.set_tooltip_text("How often the event repeats")
    return picker


class ReminderFields(Gtk.Box):
    def __init__(self, reminder):
        super().__init__(spacing=5)
        self.enabled = Gtk.CheckButton(label="Remind me", active=reminder is not None)
        reminder = reminder or Reminder()
        self.amount = Gtk.SpinButton.new_with_range(1, REMINDER_LIMITS[reminder.unit], 1)
        self.amount.add_css_class("calendar-reminder-amount")
        self.amount.set_numeric(True)
        self.amount.set_width_chars(4)
        self.amount.set_value(reminder.value)
        self.amount.set_tooltip_text("How long before the event to send a notification")
        self.units = Gtk.DropDown.new_from_strings(list(REMINDER_LIMITS))
        self.units.set_selected(list(REMINDER_LIMITS).index(reminder.unit))
        self.units.set_tooltip_text("Reminder time unit")
        before = Gtk.Label(label="before")
        before.add_css_class("popup-muted")
        for widget in (self.enabled, self.amount, self.units, before):
            self.append(widget)
        self.enabled.connect("toggled", self.update_sensitivity)
        self.units.connect("notify::selected", self.update_range)
        self.update_sensitivity()

    def selected_unit(self):
        return list(REMINDER_LIMITS)[self.units.get_selected()]

    def update_range(self, *_args):
        self.amount.set_range(1, REMINDER_LIMITS[self.selected_unit()])

    def update_sensitivity(self, *_args):
        active = self.enabled.get_sensitive() and self.enabled.get_active()
        self.amount.set_sensitive(active)
        self.units.set_sensitive(active)

    def set_timed(self, timed, *, clear=True):
        self.enabled.set_sensitive(timed)
        self.enabled.set_tooltip_text(None if timed else "Enter a start time to set a reminder")
        if not timed and clear:
            self.enabled.set_active(False)
        self.update_sensitivity()

    def value(self):
        if not self.enabled.get_sensitive() or not self.enabled.get_active():
            return None
        self.amount.update()
        return Reminder(self.amount.get_value_as_int(), self.selected_unit())


class CalendarWindow(PopupWindow):
    def __init__(self, app, events):
        super().__init__(app, "Calendar", "arch-btw-calendar")
        self.events = events
        self.active_options = None
        content = self.content
        click = Gtk.GestureClick(button=0, propagation_phase=Gtk.PropagationPhase.CAPTURE)
        click.connect("pressed", self.dismiss_options)
        content.add_controller(click)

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

        repeat_row = Gtk.Box(spacing=7)
        repeat_row.append(Gtk.Label(label="Repeat"))
        self.repeat = repeat_picker()
        repeat_row.append(self.repeat)
        content.append(repeat_row)

        self.reminder_fields = ReminderFields(None)
        self.reminder_fields.set_timed(False)
        self.time.connect("changed", lambda entry: self.reminder_fields.set_timed(bool(entry.get_text().strip())))
        content.append(self.reminder_fields)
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
        for event in events:
            row = Gtk.Box(spacing=9)
            row.add_css_class("calendar-event")
            when = Gtk.Label(label=event.time or "All day", xalign=0, width_chars=6)
            when.add_css_class("calendar-event-time")
            name = Gtk.Label(label=event.title, xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)
            name.set_tooltip_text(event.title)
            remove = Gtk.Button(label="×", tooltip_text=f"Delete {event.title}")
            remove.connect("clicked", self.remove_event, event)
            row.append(when)
            row.append(name)
            if event.repeat != "once":
                repeat_mark = Gtk.Label(label="↻", tooltip_text=REPEAT_LABELS[event.repeat])
                repeat_mark.add_css_class("calendar-event-time")
                row.append(repeat_mark)
            row.append(self.options_button(event))
            row.append(remove)
            self.rows.append(row)

    def options_button(self, event):
        label = event.reminder.label() if event.reminder else "Options"
        tooltip = "Edit event"
        if event.reminder:
            tooltip = f"Edit event · {event.reminder.description()}"
        trigger = Gtk.MenuButton(label=label, tooltip_text=tooltip)
        if event.reminder:
            trigger.add_css_class("has-reminder")
        # Let the desktop backdrop handle outside clicks instead of taking a popup grab.
        popover = Gtk.Popover(autohide=False)
        popover.add_css_class("calendar-reminder")
        trigger.set_popover(popover)
        popover.connect("map", lambda *_: self.show_options(trigger))
        popover.connect("unmap", lambda *_: self.clear_options(trigger))
        controls = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        popover.set_child(controls)

        name = Gtk.Entry(text=event.title, placeholder_text="Event name", max_length=120)
        heading = Gtk.Label(label="Edit series" if event.repeat != "once" else "Edit event", xalign=0)
        heading.add_css_class("calendar-selection")
        controls.append(heading)

        details = Gtk.Grid(column_spacing=8, row_spacing=6)
        date_label = "Start date" if event.repeat != "once" else "Date"
        day_entry = Gtk.Entry(text=event.day.isoformat(), width_chars=10, max_length=10,
                              placeholder_text="YYYY-MM-DD", tooltip_text="Date format YYYY-MM-DD")
        time_entry = Gtk.Entry(text=event.time, width_chars=8, max_length=5,
                               placeholder_text="HH:MM", tooltip_text="24-hour time, or leave blank for all day")
        for column, (caption, field) in enumerate(((date_label, day_entry), ("Time", time_entry))):
            field_label = Gtk.Label(label=caption, xalign=0)
            field_label.add_css_class("popup-muted")
            details.attach(field_label, column, 0, 1, 1)
            details.attach(field, column, 1, 1, 1)
        controls.append(name)
        controls.append(details)

        repeat_row = Gtk.Box(spacing=7)
        repeat_row.append(Gtk.Label(label="Repeat"))
        repeat = repeat_picker(event.repeat)
        repeat_row.append(repeat)
        controls.append(repeat_row)
        reminder = ReminderFields(event.reminder)
        reminder.set_timed(bool(event.time))
        time_entry.connect("changed", lambda entry: reminder.set_timed(bool(entry.get_text().strip()), clear=False))
        controls.append(reminder)
        error = Gtk.Label(xalign=0, wrap=True, max_width_chars=30, visible=False)
        error.add_css_class("popup-error")
        controls.append(error)

        def save(_widget):
            try:
                new_day = date.fromisoformat(day_entry.get_text().strip())
            except ValueError:
                error.set_label("Enter a date in YYYY-MM-DD format.")
                error.set_visible(True)
                day_entry.grab_focus()
                return
            try:
                value = reminder.value()
                if value and value != event.reminder:
                    enable_reminders()
                self.events.update(
                    event.id, new_day, time_entry.get_text(), name.get_text(),
                    list(REPEAT_LABELS)[repeat.get_selected()], value,
                )
            except ValueError as problem:
                error.set_label(str(problem))
            except (OSError, sqlite3.Error, subprocess.SubprocessError):
                error.set_label("Could not save the event settings.")
            else:
                popover.popdown()
                if new_day != event.day and new_day != self.selected_day():
                    self.calendar.set_date(GLib.DateTime.new_local(new_day.year, new_day.month, new_day.day, 12, 0, 0))
                else:
                    self.refresh()
                return
            error.set_visible(True)

        button = Gtk.Button(label="Save", halign=Gtk.Align.END)
        button.add_css_class("popup-add")
        button.connect("clicked", save)
        for field in (name, day_entry, time_entry):
            field.connect("activate", save)
        controls.append(button)
        return trigger

    def show_options(self, trigger):
        if self.active_options is not None and self.active_options is not trigger:
            self.active_options.popdown()
        self.active_options = trigger

    def clear_options(self, trigger):
        if self.active_options is trigger:
            self.active_options = None

    def dismiss_options(self, gesture, _press_count, x, y):
        trigger = self.active_options
        if trigger is None or gesture.get_current_event().get_surface() != self.get_surface():
            return
        picked = self.content.pick(x, y, Gtk.PickFlags.DEFAULT)
        if picked is not trigger and (picked is None or not picked.is_ancestor(trigger)):
            trigger.popdown()

    def show_error(self, message):
        self.error.set_label(message)
        self.error.set_visible(True)

    def add_event(self, *_args):
        title = self.name.get_text().strip()
        if not title:
            self.name.grab_focus()
            return
        try:
            reminder = self.reminder_fields.value()
            repeat = list(REPEAT_LABELS)[self.repeat.get_selected()]
            if reminder:
                enable_reminders()
            self.events.add(self.selected_day(), self.time.get_text(), title, reminder, repeat)
        except ValueError as error:
            self.show_error(str(error))
            self.time.grab_focus()
            return
        except sqlite3.Error:
            self.show_error("Could not save the event.")
            return
        except (OSError, subprocess.SubprocessError):
            self.show_error("Could not start calendar reminders. Uncheck the reminder to save just the event.")
            return
        self.name.set_text("")
        self.time.set_text("")
        self.repeat.set_selected(0)
        self.error.set_visible(False)
        self.refresh()
        self.name.grab_focus()

    def remove_event(self, _button, event):
        if event.repeat == "once":
            self.delete_event(event.id)
            return
        confirm = Gtk.AlertDialog(
            message="Delete repeating event?",
            detail="This removes every occurrence and its reminders.",
            buttons=["Cancel", "Delete series"],
            cancel_button=0,
            default_button=0,
        )

        def chosen(dialog, result):
            try:
                choice = dialog.choose_finish(result)
            except GLib.Error:
                return
            if choice == 1:
                self.delete_event(event.id)

        confirm.choose(self, None, chosen)

    def delete_event(self, event_id):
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
        window = CalendarWindow(self, Events(calendar_path()))
        window.name.grab_focus()
        return window


if __name__ == "__main__":
    raise SystemExit(CalendarApp().run())
