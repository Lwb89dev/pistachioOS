#!/bin/bash
# Install or remove the pistachioOS console session, next to the existing desktop. Run on the Switch.
#   sudo bash build/scripts/install-session.sh install|uninstall
# uninstall keeps /userdata and the apt packages.
set -euo pipefail
SRC="$(cd "$(dirname "$0")/../../configs" && pwd)"
PACKAGES=(retroarch libretro-nestopia libretro-snes9x libretro-genesisplusgx libretro-gambatte libretro-mgba)
SHARE=/usr/local/share/pistachio
PAD="Nintendo Switch Combined Joy-Cons.cfg"
LOGIND=/etc/systemd/logind.conf.d/10-pistachio-power-key.conf

[ "$(id -u)" = 0 ] || { echo "error: run with sudo" >&2; exit 1; }
grep -qs 'Nintendo Switch' /proc/device-tree/model || { echo "error: not a Nintendo Switch" >&2; exit 1; }

case "${1:-}" in
install)
    owner="${SUDO_USER:-}"
    [ -n "$owner" ] && [ "$owner" != root ] || { echo "error: run through sudo from the console user" >&2; exit 1; }
    apt-get install -y --no-install-recommends "${PACKAGES[@]}"
    for d in "" /roms /bios /saves /states /screenshots /config /logs; do
        install -d -o "$owner" -g "$(id -gn "$owner")" -m 755 "/userdata$d"
    done
    install -D -m 644 "$SRC/retroarch/retroarch.cfg" "$SHARE/retroarch.cfg"
    install -D -m 644 "$SRC/controllers/udev/$PAD" "$SHARE/autoconfig/udev/$PAD"
    install -D -m 644 "$SRC/systemd/10-pistachio-power-key.conf" "$LOGIND"
    install -D -m 755 "$SRC/session/pistachio-session" /usr/local/bin/pistachio-session
    install -D -m 644 "$SRC/session/pistachioos.desktop" /usr/share/xsessions/pistachioos.desktop
    systemctl kill -s HUP systemd-logind
    echo "installed: log out and choose pistachioOS on the login screen"
    ;;
uninstall)
    rm -f /usr/share/xsessions/pistachioos.desktop /usr/local/bin/pistachio-session "$LOGIND" \
        "$SHARE/retroarch.cfg" "$SHARE/autoconfig/udev/$PAD"
    rmdir --ignore-fail-on-non-empty "$SHARE/autoconfig/udev" "$SHARE/autoconfig" "$SHARE" 2>/dev/null || true
    systemctl kill -s HUP systemd-logind
    echo "removed: /userdata and the installed packages were kept"
    ;;
*)
    echo "usage: sudo bash $0 install|uninstall" >&2; exit 2 ;;
esac
