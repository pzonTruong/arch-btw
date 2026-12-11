"""Shared Waybar popup layout and behavior."""

from ctypes import CDLL
from pathlib import Path

import gi

CDLL("libgtk4-layer-shell.so.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Gtk4LayerShell, Pango


CALENDAR_APP_ID = "io.github.pzontruong.ArchBtwCalendar"
CLOCK_APP_ID = "io.github.pzontruong.ArchBtwClock"


class DismissBackdrop(Gtk.Window):
    """Transparent layer that catches clicks outside the popup."""

    def __init__(self, monitor, close_popup):
        super().__init__(decorated=False, focusable=False, default_width=1, default_height=1)
        self.add_css_class("waybar-popup")
        self.add_css_class("popup-backdrop")
        Gtk4LayerShell.init_for_window(self)
        Gtk4LayerShell.set_namespace(self, "arch-btw-popup-backdrop")
        Gtk4LayerShell.set_monitor(self, monitor)
        Gtk4LayerShell.set_layer(self, Gtk4LayerShell.Layer.TOP)
        Gtk4LayerShell.set_exclusive_zone(self, -1)
        Gtk4LayerShell.set_keyboard_mode(self, Gtk4LayerShell.KeyboardMode.NONE)
        for edge in (
            Gtk4LayerShell.Edge.TOP, Gtk4LayerShell.Edge.RIGHT,
            Gtk4LayerShell.Edge.BOTTOM, Gtk4LayerShell.Edge.LEFT,
        ):
            Gtk4LayerShell.set_anchor(self, edge, True)

        click = Gtk.GestureClick(button=0)
        click.connect("pressed", lambda *_: close_popup())
        self.add_controller(click)


class PopupWindow(Gtk.ApplicationWindow):
    def __init__(self, app, title, namespace, height=-1):
        super().__init__(
            application=app, title=title, default_width=380, default_height=height, resizable=False,
        )
        self.backdrops = []
        self.add_css_class("waybar-popup")
        if Gtk4LayerShell.is_supported():
            Gtk4LayerShell.init_for_window(self)
            Gtk4LayerShell.set_namespace(self, namespace)
            Gtk4LayerShell.set_layer(self, Gtk4LayerShell.Layer.OVERLAY)
            for edge in (Gtk4LayerShell.Edge.TOP, Gtk4LayerShell.Edge.RIGHT):
                Gtk4LayerShell.set_anchor(self, edge, True)
                Gtk4LayerShell.set_margin(self, edge, 8)
            Gtk4LayerShell.set_keyboard_mode(self, Gtk4LayerShell.KeyboardMode.EXCLUSIVE)
            self.connect("map", self.show_backdrops)
            self.connect("unmap", self.hide_backdrops)

        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect("key-pressed", self.on_key)
        self.add_controller(keys)
        self.content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=11)
        self.content.add_css_class("popup-content")
        self.set_child(self.content)

    def show_backdrops(self, *_args):
        for monitor in self.get_display().get_monitors():
            backdrop = DismissBackdrop(monitor, self.close)
            self.backdrops.append(backdrop)
            backdrop.set_visible(True)

    def hide_backdrops(self, *_args):
        for backdrop in self.backdrops:
            backdrop.destroy()
        self.backdrops.clear()

    def on_key(self, _controller, key, *_args):
        if key == Gdk.KEY_Escape:
            self.close()
            return True
        return False


class PopupApplication(Gtk.Application):
    def __init__(self, app_id, other_app_id):
        super().__init__(application_id=app_id)
        self.other_app_id = other_app_id
        close = Gio.SimpleAction.new("close", None)
        close.connect("activate", lambda *_: self.close_window())
        self.add_action(close)

    def close_window(self):
        if window := self.get_active_window():
            window.close()

    def do_activate(self):
        if self.get_active_window():
            self.close_window()
            return
        if connection := self.get_dbus_connection():
            connection.call(
                self.other_app_id, "/" + self.other_app_id.replace(".", "/"),
                "org.gtk.Actions", "Activate", GLib.Variant("(sava{sv})", ("close", [], {})),
                None, Gio.DBusCallFlags.NO_AUTO_START, 1000, None, None,
            )
        provider = Gtk.CssProvider()
        provider.load_from_path(str(Path(__file__).with_name("popup.css")))
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )
        self.build_window().present()
