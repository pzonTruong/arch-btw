"""The clock panel opened from Waybar's time and active alerts."""

import math
import subprocess
import time

from popup_window import CALENDAR_APP_ID, CLOCK_APP_ID, Gio, Gtk, PopupApplication, PopupWindow


class ClockWindow(PopupWindow):
    def __init__(self, app, clock):
        super().__init__(app, "Timers & alarms", "arch-btw-clock", height=430)
        self.clock = clock
        self.alerts = None

        header = Gtk.Box(spacing=7)
        heading = Gtk.Label(label="Timers & alarms", xalign=0, hexpand=True)
        heading.add_css_class("popup-title")
        close = Gtk.Button(label="×", tooltip_text="Close clock tools")
        close.connect("clicked", lambda *_: self.close())
        header.append(heading)
        header.append(close)
        self.content.append(header)

        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.NONE)
        self.duration = Gtk.Entry(placeholder_text="e.g. 15m or 1h 30m", max_length=32, hexpand=True)
        self.duration.connect("activate", self.start_countdown)
        timer_page = self.create_form("Duration", self.duration, "Start timer", self.start_countdown)
        presets = Gtk.Box(spacing=5, homogeneous=True)
        for minutes in (5, 15, 25):
            button = Gtk.Button(label=f"{minutes} min")
            button.connect("clicked", self.start_preset, minutes)
            presets.append(button)
        timer_page.append(presets)
        self.stack.add_titled(timer_page, "countdown", "Countdown")

        self.alarm_time = Gtk.Entry(placeholder_text="e.g. 07:30", max_length=5, hexpand=True)
        self.alarm_time.connect("activate", self.set_alarm)
        alarm_page = self.create_form("Local time (24-hour)", self.alarm_time, "Set alarm", self.set_alarm)
        hint = Gtk.Label(label="Rings at the next occurrence of this time.", xalign=0)
        hint.add_css_class("popup-muted")
        alarm_page.append(hint)
        self.stack.add_titled(alarm_page, "alarm", "Alarm")

        tabs = Gtk.StackSwitcher(stack=self.stack)
        tabs.add_css_class("clock-tabs")
        self.content.append(tabs)
        self.content.append(self.stack)
        self.error = Gtk.Label(wrap=True, xalign=0, visible=False)
        self.error.add_css_class("popup-error")
        self.content.append(self.error)
        self.stack.connect("notify::visible-child-name", lambda *_: self.error.set_visible(False))

        active = Gtk.Label(label="Active alerts", xalign=0)
        active.add_css_class("calendar-selection")
        self.content.append(active)
        self.rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        list_view = Gtk.ScrolledWindow(
            hscrollbar_policy=Gtk.PolicyType.NEVER,
            propagate_natural_height=True,
            max_content_height=178,
        )
        list_view.set_child(self.rows)
        self.content.append(list_view)

        with clock.edit_state():
            pass
        directory = Gio.File.new_for_path(str(clock.state_path().parent))
        self.monitor = directory.monitor_directory(Gio.FileMonitorFlags.WATCH_MOVES, None)
        self.monitor.connect("changed", self.refresh)
        self.connect("close-request", self.stop_monitor)
        self.refresh()

    def create_form(self, caption, entry, label, submit):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        page.append(Gtk.Label(label=caption, xalign=0))
        row = Gtk.Box(spacing=7)
        button = Gtk.Button(label=label)
        button.add_css_class("popup-add")
        button.connect("clicked", submit)
        row.append(entry)
        row.append(button)
        page.append(row)
        return page

    def stop_monitor(self, *_args):
        self.monitor.cancel()
        return False

    def show_error(self, message):
        self.error.set_label(message)
        self.error.set_visible(True)

    def schedule(self, kind, timestamp):
        try:
            self.clock.schedule(kind, timestamp)
        except subprocess.CalledProcessError:
            self.show_error("Could not schedule the alert. Check that your user session is running.")
            return False
        self.error.set_visible(False)
        self.refresh()
        return True

    def start_preset(self, _button, minutes):
        self.schedule("timer", math.ceil(time.time() + minutes * 60))

    def start_countdown(self, *_args):
        try:
            seconds = self.clock.duration_seconds(self.duration.get_text())
        except ValueError as error:
            self.show_error(str(error))
            self.duration.grab_focus()
            return
        if self.schedule("timer", math.ceil(time.time() + seconds)):
            self.duration.set_text("")

    def set_alarm(self, *_args):
        try:
            timestamp = self.clock.next_alarm(self.alarm_time.get_text().strip())
        except ValueError as error:
            self.show_error(str(error))
            self.alarm_time.grab_focus()
            return
        if self.schedule("alarm", timestamp):
            self.alarm_time.set_text("")

    def change_alert(self, _button, action, alert_id):
        try:
            self.clock.change_alert(action, alert_id)
        except subprocess.CalledProcessError:
            self.show_error("Could not update this alert.")
            return
        self.error.set_visible(False)
        self.refresh()

    def refresh(self, *_args):
        alerts = self.clock.read_state()["alerts"]
        if alerts == self.alerts:
            return
        self.alerts = alerts
        while child := self.rows.get_first_child():
            self.rows.remove(child)
        if not alerts:
            empty = Gtk.Label(label="No active alerts", xalign=0)
            empty.add_css_class("popup-muted")
            self.rows.append(empty)
        for alert_id, alert in alerts.items():
            row = Gtk.Box(spacing=6)
            row.add_css_class("calendar-event")
            paused = alert["deadline"] is None
            kind = "Alarm" if alert["kind"] == "alarm" else "Countdown"
            detail = (f'{self.clock.clock_digits(alert["remaining"])} left · Paused' if paused
                      else self.clock.local_time(alert["deadline"]))
            labels = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
            labels.append(Gtk.Label(label=kind, xalign=0))
            subtitle = Gtk.Label(label=detail, xalign=0)
            subtitle.add_css_class("popup-muted")
            labels.append(subtitle)
            row.append(labels)
            if alert["kind"] == "timer":
                toggle = Gtk.Button(label="Resume" if paused else "Pause")
                toggle.connect("clicked", self.change_alert, "toggle", alert_id)
                row.append(toggle)
            cancel = Gtk.Button(label="×", tooltip_text=f"Cancel {kind.lower()}")
            cancel.connect("clicked", self.change_alert, "cancel", alert_id)
            row.append(cancel)
            self.rows.append(row)


class ClockApp(PopupApplication):
    def __init__(self, clock, *, alarm=False):
        super().__init__(CLOCK_APP_ID, CALENDAR_APP_ID)
        self.clock = clock
        self.alarm = alarm

    def build_window(self):
        window = ClockWindow(self, self.clock)
        if self.alarm:
            window.stack.set_visible_child_name("alarm")
            window.alarm_time.grab_focus()
        return window


def open_clock_popup(clock, *, alarm=False):
    return ClockApp(clock, alarm=alarm).run([])
