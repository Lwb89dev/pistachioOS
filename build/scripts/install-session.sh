#!/bin/bash
# Make pistachioOS the system interface, or give the display back to the desktop. Run on the Switch.
#   sudo bash build/scripts/install-session.sh install|uninstall
# The desktop packages stay installed: they are the fallback if the interface cannot start.
# uninstall keeps /userdata and the apt packages.
set -euo pipefail
SRC="$(cd "$(dirname "$0")/../../configs" && pwd)"
PACKAGES=(xinit x11-utils x11-xserver-utils xinput xserver-xorg-legacy retroarch libretro-nestopia libretro-snes9x libretro-genesisplusgx libretro-gambatte libretro-mgba)
SHARE=/usr/local/share/pistachio
PAD="Nintendo Switch Combined Joy-Cons.cfg"
UNIT=/etc/systemd/system/pistachio-ui.service
DM=/etc/systemd/system/display-manager.service
LOGIND=/etc/systemd/logind.conf.d/10-pistachio-power-key.conf
XINPUT=/etc/X11/xorg.conf.d/90-pistachio-input.conf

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
    install -D -m 644 "$SRC/retroarch/system.cfg" "$SHARE/system.cfg"
    install -D -m 644 "$SRC/controllers/udev/$PAD" "$SHARE/autoconfig/udev/$PAD"
    install -D -m 644 "$SRC/controllers/sdl2/$PAD" "$SHARE/autoconfig/sdl2/$PAD"
    install -D -m 644 "$SRC/systemd/10-pistachio-power-key.conf" "$LOGIND"
    install -D -m 644 "$SRC/xorg/90-pistachio-input.conf" "$XINPUT"
    install -D -m 755 "$SRC/session/pistachio-session" /usr/local/bin/pistachio-session
    install -D -m 755 "$SRC/session/pistachio-volume" /usr/local/bin/pistachio-volume
    sed "s/@USER@/$owner/" "$SRC/systemd/pistachio-ui.service" > "$UNIT"
    chmod 644 "$UNIT"
    rm -f /usr/share/xsessions/pistachioos.desktop  # from the first version of this script
    systemctl daemon-reload
    systemctl enable --force pistachio-ui.service
    systemctl kill -s HUP systemd-logind
    echo "installed: pistachioOS now starts at boot. To switch to it now: sudo systemctl start pistachio-ui"
    ;;
uninstall)
    systemctl disable pistachio-ui.service || true
    ln -sfn /lib/systemd/system/lightdm.service "$DM"
    rm -f "$UNIT" "$LOGIND" "$XINPUT" /usr/local/bin/pistachio-session /usr/local/bin/pistachio-volume \
        "$SHARE/retroarch.cfg" "$SHARE/system.cfg" "$SHARE/autoconfig/udev/$PAD" "$SHARE/autoconfig/sdl2/$PAD"
    rmdir --ignore-fail-on-non-empty "$SHARE/autoconfig/udev" "$SHARE/autoconfig/sdl2" "$SHARE/autoconfig" "$SHARE" 2>/dev/null || true
    systemctl daemon-reload
    systemctl kill -s HUP systemd-logind
    echo "removed: the desktop returns at the next boot. /userdata and the packages were kept"
    ;;
*)
    echo "usage: sudo bash $0 install|uninstall" >&2; exit 2 ;;
esac
