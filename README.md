# Arch Btw

A pastel Hyprland desktop from a ThinkPad T480. It includes a 44 px Waybar, translucent windows with distinct focus borders, a Rofi launcher with a centered search field, and an original sunrise wallpaper.

## Preview

All screenshots use the bundled sunrise wallpaper.

### Desktop

![Hyprland desktop with pastel Waybar and a translucent terminal over the sunrise wallpaper](assets/screenshots/desktop.png)

### Super+R launcher

![Translucent Rofi app launcher with a centered search field, lavender selection, scrollbar, and keyboard hints](assets/screenshots/launcher.png)

Open the app launcher from the Waybar grid icon or with **Super+R**.

### Alt+Tab window switcher

![Pastel Alt+Tab window list over the bundled sunrise wallpaper, showing three sample windows and the Release Alt to switch hint](assets/screenshots/window-switcher.png)

Tap **Alt+Tab** to switch to the previous window. Keep holding **Alt** after pressing **Tab** to open the window list, then press **Tab** again to cycle. Release **Alt** to switch to the highlighted window, or press **Esc** to cancel.

### Wi-Fi popup

![Pastel L1p0-Menus Wi-Fi popup with dark labels on lavender buttons, showing one connected network and two available networks](assets/screenshots/wifi.png)

The Wi-Fi preview uses fictional network names.

### Calendar

![Calendar on the bundled sunrise wallpaper with the Options menu open, showing editable name, date, and time fields plus repeat and reminder settings](assets/screenshots/calendar.png)

### Countdown

![Countdown tab showing duration entry, presets, and active alerts](assets/screenshots/countdown.png)

### Alarm

![Alarm tab showing a 24-hour time entry and active alerts](assets/screenshots/alarm.png)

The calendar and clock previews use sample events and alerts.

## Install on Arch Linux

Use an up-to-date Arch system with support for Hyprland’s Lua configuration. This setup was developed on Hyprland 0.57.2. Run the installer as your desktop user.

```bash
git clone https://github.com/pzonTruong/arch-btw.git
cd arch-btw
./install.sh --dry-run
./install.sh --deps
```

Sign out and back into Hyprland after installation. Use `./install.sh` without `--deps` if you already have the packages. The installer backs up files it replaces to `${XDG_STATE_HOME:-~/.local/state}/arch-btw/backups/` and prints the backup path. It leaves display manager, network service, and audio service setup to your existing Arch installation.

The desktop includes Waybar, Rofi and Hyprlauncher, Hyprpaper, SwayNC, Ghostty, and Fcitx5 with English, Vietnamese Telex, and Chinese Pinyin. The Waybar connectivity icon shows network status. A lavender underline indicates that Bluetooth is on, and hovering shows the Bluetooth state. With the optional [L1p0-Menus package](https://aur.archlinux.org/packages/l1p0-menus-git), **Super+Alt+W** opens a shared Wi-Fi and Bluetooth popup. Without L1p0-Menus, the shortcut opens Network Connections, and Bluetooth Manager is available in the app launcher.

## Wallpaper

The installer uses the bundled sunrise by default. To use a different PNG, run this command.

```bash
./install.sh --wallpaper /path/to/wallpaper.png
```

Hyprpaper loads the installed copy from `~/Pictures/wallpapers/arch-btw.png`. The original artwork for this repo is available as [PNG](assets/sunrise.png) and [SVG](assets/sunrise.svg).

## Shortcuts

Waybar shows the current media title during playback and clears it when playback stops or you close the playing tab.

Click the **date** to open the calendar. Underlined dates have events. Select a day to see its events, then enter a name and optional 24-hour time to add an event. Events are stored locally on this computer. Click outside the calendar or press **Esc** to close it.

For a timed event, turn on **Remind me** and choose a number and unit, from minutes through years. Use **Repeat** to schedule an event daily, weekly, monthly, or yearly. Monthly and yearly events use the last day of shorter months when needed. Use **Options** or the reminder badge to edit the name, date, time, repeat rule, or reminder. Editing a repeating event applies to the whole series. Each occurrence can send its own notification while your user session is running, even with the calendar closed.

Click the **time** to start a countdown or set a one-time alarm in local 24-hour time. The newest alert appears in the center of Waybar. Click its countdown to manage active alerts, use the pause or play button to pause or resume a countdown, or use **×** to cancel the displayed alert. Alerts use desktop notifications and the system alarm sound while your systemd user session is active.

| Shortcut | Action |
| --- | --- |
| Super+R | Open or close the pastel app launcher |
| Alt+Tab | Tap to switch to the previous window, or hold Alt to cycle through the window list |
| Super+Q / Super+E | Open Ghostty or Dolphin |
| Super+Tab | Cycle through open workspaces on the current monitor with a short slide and fade |
| Super+Arrows | Focus a neighboring window |
| Super+Shift+Arrows | Move the focused window |
| Super+Ctrl+Arrows | Resize the focused window. Hold an arrow to keep resizing |
| Super+1–0 | Switch workspaces |
| Super+Shift+1–0 | Move a window to a workspace |
| Super+D | Show the desktop |
| Super+N | Open notifications |
| Super+Alt+C | Open the calendar |
| Super+Alt+T | Open the Alarm tab with the time field focused |
| Super+Alt+W | Open the shared Wi-Fi and Bluetooth popup |
| Super+Alt+1 / 2 / 3 | Select English, Vietnamese, or Chinese |
| Super+Shift+S | Capture a region |

## Optional laptop power profiles

On systems with UPower and a working Performance profile in `power-profiles-daemon`, this service uses Performance on AC and Power Saver on battery.

```bash
./install.sh --deps --power-profiles
systemctl --user enable --now t480-power-profile.service
```

To stop automatic switching, run `systemctl --user disable --now t480-power-profile.service`.

## Restore previous settings

Use the backup path printed by the installer. The `config/` directory holds previous versions relative to your config directory. The `home/` directory holds previous versions relative to your home directory. Restore the files you want and sign in again. Files that were new have no backup.

## Credits

The Hyprland configuration builds on the upstream example under the [Hyprland license](licenses/hyprland.txt). The popup stylesheet adapts [L1p0-Menus](https://github.com/L1p0-M/l1p0-menus) under its [MIT license](licenses/l1p0-menus.txt).
