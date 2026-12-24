#!/bin/bash
# Replace the Ubuntu boot screens with the pistachioOS ones, or put them back. Run on the Switch.
#   sudo bash build/scripts/install-splash.sh install|uninstall
# There are two: the Hekate logo on the FAT32 partition, then Plymouth while Linux starts.
# Only pictures change. The boot configuration, the kernel and the initramfs are not touched.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
THEME=/usr/share/plymouth/themes/pistachio
LINK=/usr/share/plymouth/themes/default.plymouth
FAT=/dev/mmcblk0p1
LOGO=switchroot/ubuntu-noble/bootlogo_ubuntu.bmp  # logopath in bootloader/ini/L4T-noble.ini
NEW_LOGO="$ROOT/assets/branding/hekate-bootlogo.bmp"

[ "$(id -u)" = 0 ] || { echo "error: run with sudo" >&2; exit 1; }
grep -qs 'Nintendo Switch' /proc/device-tree/model || { echo "error: not a Nintendo Switch" >&2; exit 1; }

mnt=""
cleanup() { [ -z "$mnt" ] || { umount "$mnt" 2>/dev/null || true; rmdir "$mnt"; }; }
trap cleanup EXIT
mount_fat() {
    [ "$(blkid -o value -s TYPE "$FAT")" = vfat ] || { echo "error: $FAT is not FAT32" >&2; exit 1; }
    mnt="$(mktemp -d)"
    mount -t vfat -o rw,nosuid,nodev,noexec "$FAT" "$mnt"
    [ -f "$mnt/$LOGO" ] || { echo "error: $LOGO not found, Hekate logo left as it is" >&2; exit 1; }
}
# Copy next to the target, check, then rename, so an interrupted copy never leaves half a logo.
put() {
    cp "$1" "$2.new"; sync -f "$2.new"
    cmp -s "$1" "$2.new" || { rm -f "$2.new"; echo "error: copy to the SD card failed" >&2; exit 1; }
    mv -f "$2.new" "$2"; sync -f "$2"
}

case "${1:-}" in
install)
    for f in pistachio.plymouth pistachio.script splash.png; do
        install -D -m 644 "$ROOT/configs/plymouth/pistachio/$f" "$THEME/$f"
    done
    update-alternatives --install "$LINK" default.plymouth "$THEME/pistachio.plymouth" 300
    update-alternatives --set default.plymouth "$THEME/pistachio.plymouth"
    mount_fat
    [ -f "$mnt/$LOGO.orig" ] || put "$mnt/$LOGO" "$mnt/$LOGO.orig"
    put "$NEW_LOGO" "$mnt/$LOGO"
    echo "installed: the pistachioOS boot screens appear from the next start"
    ;;
uninstall)
    update-alternatives --remove default.plymouth "$THEME/pistachio.plymouth"
    rm -f "$THEME/pistachio.plymouth" "$THEME/pistachio.script" "$THEME/splash.png"
    [ ! -d "$THEME" ] || rmdir --ignore-fail-on-non-empty "$THEME"
    mount_fat
    if [ -f "$mnt/$LOGO.orig" ]; then put "$mnt/$LOGO.orig" "$mnt/$LOGO"; rm -f "$mnt/$LOGO.orig"; fi
    echo "removed: the Ubuntu boot screens are back"
    ;;
*)
    echo "usage: sudo bash $0 install|uninstall" >&2; exit 2 ;;
esac
