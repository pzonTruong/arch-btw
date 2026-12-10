import subprocess

from gi.repository import Gio, GLib


def apply_profile(upower):
    on_battery = upower.get_cached_property("OnBattery")
    if on_battery is None:
        return

    profile = "power-saver" if on_battery.get_boolean() else "performance"
    subprocess.run(["/usr/bin/powerprofilesctl", "set", profile], check=True)
    print(f"Applied {profile}", flush=True)


def main():
    upower = Gio.DBusProxy.new_for_bus_sync(
        Gio.BusType.SYSTEM,
        Gio.DBusProxyFlags.NONE,
        None,
        "org.freedesktop.UPower",
        "/org/freedesktop/UPower",
        "org.freedesktop.UPower",
        None,
    )
    loop = GLib.MainLoop()

    def power_source_changed(proxy, changed, _invalidated):
        if "OnBattery" in changed.unpack():
            try:
                apply_profile(proxy)
            except subprocess.CalledProcessError as error:
                print(error, flush=True)
                loop.quit()

    upower.connect("g-properties-changed", power_source_changed)
    if upower.get_cached_property("OnBattery") is None:
        raise RuntimeError("UPower does not report a power source")
    apply_profile(upower)
    loop.run()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
