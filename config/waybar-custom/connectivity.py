#!/usr/bin/env python3
import json

import gi

gi.require_version("NM", "1.0")
from gi.repository import Gio, GLib, NM


WIFI_ICONS = "󰤯󰤟󰤢󰤥󰤨"


def bluetooth_status(manager):
    powered = []
    for device in manager.get_objects():
        adapter = device.get_interface("org.bluez.Adapter1")
        if adapter is not None:
            state = adapter.get_cached_property("Powered")
            if state is not None:
                powered.append(state.get_boolean())
    if any(powered):
        return "on"
    return "off" if powered else "unavailable"


def network_status(network, devices):
    if not network.get_nm_running():
        return "󰖪", "disconnected", "NetworkManager unavailable", None

    ethernet = False
    for device in devices:
        if device.get_state() != NM.DeviceState.ACTIVATED:
            continue
        if isinstance(device, NM.DeviceWifi):
            access_point = device.get_active_access_point()
            if access_point is not None:
                strength = access_point.get_strength()
                ssid = access_point.get_ssid()
                name = NM.utils_ssid_to_utf8(ssid.get_data()) if ssid else "Wi-Fi"
                icon = WIFI_ICONS[min(strength // 20, len(WIFI_ICONS) - 1)]
                return icon, "wifi", f"{name or 'Wi-Fi'} ({strength}%)", access_point
        ethernet |= isinstance(device, NM.DeviceEthernet)

    if ethernet:
        return "󰈀", "ethernet", "Ethernet connected", None
    status = "Wi-Fi disconnected" if network.wireless_get_enabled() else "Wi-Fi disabled"
    return "󰖪", "disconnected", status, None


class Connectivity:
    def __init__(self):
        self.network = NM.Client.new(None)
        self.bluetooth = Gio.DBusObjectManagerClient.new_for_bus_sync(
            Gio.BusType.SYSTEM,
            Gio.DBusObjectManagerClientFlags.DO_NOT_AUTO_START,
            "org.bluez",
            "/",
        )
        self.watched = {}
        self.pending = False
        self.previous = None

        for signal in ("device-added", "device-removed", "notify::nm-running", "notify::wireless-enabled"):
            self.network.connect(signal, self.queue_update)
        for signal in ("interface-proxy-properties-changed", "object-added", "object-removed",
                       "interface-added", "interface-removed", "notify::name-owner"):
            self.bluetooth.connect(signal, self.queue_update)
        self.update()

    def queue_update(self, *_args):
        if not self.pending:
            self.pending = True
            GLib.idle_add(self.update)

    def update(self):
        self.pending = False
        devices = self.network.get_devices()
        icon, link, description, access_point = network_status(self.network, devices)
        sources = {}
        for device in devices:
            if isinstance(device, NM.DeviceWifi):
                sources[device] = ("notify::state", "notify::active-access-point")
            elif isinstance(device, NM.DeviceEthernet):
                sources[device] = ("notify::state",)
        if access_point is not None:
            sources[access_point] = ("notify::strength",)

        for source in self.watched.keys() - sources.keys():
            for handler in self.watched.pop(source):
                source.disconnect(handler)
        for source in sources.keys() - self.watched.keys():
            self.watched[source] = [source.connect(signal, self.queue_update) for signal in sources[source]]

        bluetooth = bluetooth_status(self.bluetooth)
        status = {
            "text": icon,
            "class": [link, f"bluetooth-{bluetooth}"],
            "tooltip": f"{description}\nBluetooth: {bluetooth}\nSuper+Alt+W opens connectivity settings",
        }
        if status != self.previous:
            print(json.dumps(status, ensure_ascii=False), flush=True)
            self.previous = status
        return GLib.SOURCE_REMOVE


if __name__ == "__main__":
    connectivity = Connectivity()
    GLib.MainLoop().run()
