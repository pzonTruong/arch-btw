#!/usr/bin/env bash
set -euo pipefail

usage() {
    cat <<'EOF'
Usage: ./install.sh [--deps] [--dry-run] [--wallpaper PATH] [--power-profiles]

  --deps            Install dependencies from the Arch repositories with pacman.
  --dry-run         Print the destinations without changing files or packages.
  --wallpaper PATH  Install your own PNG wallpaper.
  --power-profiles  Copy the optional AC/battery profile service.
EOF
}

repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
config_dir=${XDG_CONFIG_HOME:-"$HOME/.config"}
state_dir=${XDG_STATE_HOME:-"$HOME/.local/state"}
wallpaper="$repo/assets/sunrise.png"
wallpaper_path="$HOME/Pictures/wallpapers/arch-btw.png"
dry_run=false
install_dependencies=false
power_profiles=false

while (($#)); do
    case "$1" in
        --deps) install_dependencies=true ;;
        --dry-run) dry_run=true ;;
        --power-profiles) power_profiles=true ;;
        --wallpaper)
            if (($# < 2)); then usage >&2; exit 2; fi
            wallpaper=$2
            shift
            ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; exit 2 ;;
    esac
    shift
done

if ((EUID == 0)); then
    printf '%s\n' 'Run this installer from your regular desktop account.' >&2
    exit 1
fi
if [[ ! -f "$wallpaper" || "$(od -An -tx1 -N8 -- "$wallpaper" | tr -d ' \n')" != 89504e470d0a1a0a ]]; then
    printf 'Choose a readable PNG wallpaper. Received %s\n' "$wallpaper" >&2
    exit 2
fi

if "$install_dependencies"; then
    packages=(
        hyprland hyprland-guiutils hyprlauncher hyprpaper rofi
        swaync ghostty dolphin networkmanager network-manager-applet
        nm-connection-editor libnm bluez bluez-utils blueman upower python-gobject gtk4-layer-shell
        pipewire-audio pipewire-pulse wireplumber playerctl pavucontrol
        fcitx5 fcitx5-configtool fcitx5-gtk fcitx5-qt
        fcitx5-unikey fcitx5-chinese-addons
        grim slurp wl-clipboard libnotify sound-theme-freedesktop jq brightnessctl btop
        noto-fonts noto-fonts-cjk ttf-jetbrains-mono-nerd
    )
    if ! command -v waybar >/dev/null; then packages+=(waybar); fi
    if "$power_profiles"; then packages+=(power-profiles-daemon); fi
    if "$dry_run"; then
        printf 'Pacman packages: %s\n' "${packages[*]}"
    else
        sudo pacman -S --needed "${packages[@]}"
    fi
fi

backup=
if ! "$dry_run"; then
    mkdir -p "$state_dir/arch-btw/backups"
    backup=$(mktemp -d "$state_dir/arch-btw/backups/$(date +%Y%m%d-%H%M%S)-XXXXXX")
fi

install_file() {
    local source=$1 destination=$2 backup_entry=$3 temporary
    if "$dry_run"; then
        if [[ -e "$destination" || -L "$destination" ]]; then
            printf 'Back up and replace %s\n' "$destination"
        else
            printf 'Install %s\n' "$destination"
        fi
        return
    fi
    if [[ -d "$destination" ]]; then
        printf 'A directory blocks %s\n' "$destination" >&2
        return 1
    fi
    if [[ -e "$destination" || -L "$destination" ]]; then
        mkdir -p "$(dirname -- "$backup/$backup_entry")"
        cp -a -- "$destination" "$backup/$backup_entry"
    fi
    mkdir -p "$(dirname -- "$destination")"
    temporary=$(mktemp "$(dirname -- "$destination")/.arch-btw-XXXXXX")
    if ! install -m "$(stat -c '%a' -- "$source")" -- "$source" "$temporary" ||
        ! mv -fT -- "$temporary" "$destination"; then
        unlink "$temporary"
        return 1
    fi
}

if ! "$dry_run"; then printf 'Backups: %s\n' "$backup"; fi
while IFS= read -r -d '' source; do
    relative=${source#"$repo/config/"}
    install_file "$source" "$config_dir/$relative" "config/$relative"
done < <(find "$repo/config" -type f -print0 | sort -z)
install_file "$wallpaper" "$wallpaper_path" 'home/Pictures/wallpapers/arch-btw.png'

if "$power_profiles"; then
    install_file "$repo/extras/power-profiles/t480-power-profile.py" \
        "$HOME/.local/libexec/t480-power-profile.py" 'home/.local/libexec/t480-power-profile.py'
    install_file "$repo/extras/power-profiles/t480-power-profile.service" \
        "$config_dir/systemd/user/t480-power-profile.service" 'config/systemd/user/t480-power-profile.service'
fi

if ! "$dry_run"; then
    printf '%s\n' 'Sign out and back into Hyprland to start the desktop with these settings.'
    if "$power_profiles"; then
        printf '%s\n' 'Enable the power service with systemctl --user enable --now t480-power-profile.service'
    fi
fi
