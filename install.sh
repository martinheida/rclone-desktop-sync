#!/bin/bash
# Fresh, unprivileged user installation. Never creates/updates a cloud remote.
set -euo pipefail
umask 077
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
[[ $EUID != 0 ]] || { echo "Run as your desktop user, not root." >&2; exit 1; }
for cmd in rclone flock zenity notify-send python3 systemctl xdg-open; do
    command -v "$cmd" >/dev/null || { echo "Missing dependency: $cmd" >&2; exit 1; }
done
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else "Python 3.10+ required")'
python3 src/config.py --check-rclone
systemctl --user show-environment >/dev/null || { echo "A systemd user manager is required." >&2; exit 1; }
bash -n src/cloud-sync.sh

BIN="$HOME/.local/bin"
LIB="$HOME/.local/lib/rclone-desktop-sync"
UNITS="$HOME/.config/systemd/user"
CONF="$HOME/.config/rclone-desktop-sync"
COMMANDS=(cloud-sync-init cloud-sync cloud-force cloud-preview cloud-review cloud-status cloud-log cloud-pause cloud-resume cloud-backup)
# No silent updates, migrations, or collision with a preexisting setup.
for p in "$LIB" "$UNITS/cloud-sync.service" "$UNITS/cloud-sync.timer" "$BIN/cloud-sync.sh"; do
    if [[ -e "$p" || -L "$p" ]]; then echo "Existing installation/collision: $p" >&2; exit 1; fi
done
for name in "${COMMANDS[@]}"; do
    p="$BIN/$name"
    if [[ -e "$p" || -L "$p" ]]; then echo "Existing command: $p" >&2; exit 1; fi
    if command -v "$name" >/dev/null; then echo "Command already in PATH: $name" >&2; exit 1; fi
done
for unit in cloud-sync.service cloud-sync.timer; do
    if systemctl --user cat "$unit" >/dev/null 2>&1; then
        echo "Existing systemd unit: $unit" >&2; exit 1
    fi
done

mkdir -p -- "$BIN" "$LIB" "$UNITS" "$CONF"
if [[ ! -e "$CONF/config.json" && ! -L "$CONF/config.json" ]]; then
    install -m 600 config.example.json "$CONF/config.json"
fi
install -m 700 src/cloud-sync.sh "$LIB/cloud-sync.sh"
install -m 600 src/config.py "$LIB/config.py"
for name in "${COMMANDS[@]}"; do ln -s -- "$LIB/cloud-sync.sh" "$BIN/$name"; done
install -m 644 systemd/cloud-sync.{service,timer} "$UNITS/"
systemctl --user daemon-reload
# Import only desktop-related variables already present in this terminal.
vars=()
for var in DISPLAY WAYLAND_DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS; do
    [[ -z "${!var:-}" ]] || vars+=("$var")
done
if (( ${#vars[@]} )); then
    systemctl --user import-environment "${vars[@]}" || echo "Warning: Desktop environment not imported."
fi
printf '\nInstalled, NOT enabled. Edit %s/config.json and follow README initialization.\n' "$CONF"
case ":$PATH:" in
    *":$BIN:"*) ;;
    *) echo 'Add ~/.local/bin to PATH (see README and docs/TROUBLESHOOTING.md).' ;;
esac
