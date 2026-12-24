#!/bin/bash
# Package Pistachio Drop for a release: package-drop.sh VERSION. Writes a .deb and a .tar.gz to tools/out/.
# Files are listed one by one and owned by root, so nothing about the build machine ends up inside.
set -euo pipefail
version="${1:?usage: package-drop.sh VERSION}"
[[ $version =~ ^[0-9]+(\.[0-9]+)*$ ]] || { echo "bad version: $version" >&2; exit 1; }
cd "$(dirname "$0")/../.."
app=apps/pistachio-drop
id=io.github.lwb89dev.PistachioDrop
icon=icons/hicolor/scalable/apps/$id.svg
out="$PWD/tools/out"
mkdir -p "$out"
work="$(mktemp -d -p "$out")"
trap 'find "$work" -depth -delete' EXIT
pack() { tar --owner=0 --group=0 --numeric-owner --mtime=@"${SOURCE_DATE_EPOCH:-1766448000}" --sort=name -czf "$@"; }

portable="$work/pistachio-drop-$version"
install -D -m 755 -t "$portable" $app/pistachio-drop $app/install.sh
install -m 644 -t "$portable" $app/console.py $app/covers.py $app/fusee.py $app/hekate.py $app/70-pistachio-drop.rules $app/README.md LICENSE
install -D -m 644 $app/$icon "$portable/$icon"
pack "$out/pistachio-drop-$version.tar.gz" -C "$work" "pistachio-drop-$version"

root="$work/root"
install -D -m 755 $app/pistachio-drop "$root/usr/share/pistachio-drop/pistachio-drop"
install -m 644 -t "$root/usr/share/pistachio-drop" $app/console.py $app/covers.py $app/fusee.py $app/hekate.py
install -D -m 644 $app/$icon "$root/usr/share/$icon"
install -D -m 644 $app/70-pistachio-drop.rules "$root/usr/lib/udev/rules.d/70-pistachio-drop.rules"
install -D -m 644 LICENSE "$root/usr/share/doc/pistachio-drop/copyright"
mkdir -p "$root/usr/bin" "$work/data"
ln -s ../share/pistachio-drop/pistachio-drop "$root/usr/bin/pistachio-drop"
XDG_DATA_HOME="$work/data" $app/install.sh > /dev/null
sed 's|^Exec=.*|Exec=pistachio-drop %F|' "$work/data/applications/$id.desktop" > "$work/entry"
install -D -m 644 "$work/entry" "$root/usr/share/applications/$id.desktop"
mkdir "$work/control"
cat > "$work/control/control" <<END
Package: pistachio-drop
Version: $version
Architecture: all
Maintainer: pistachioOS
Section: games
Priority: optional
Depends: python3 (>= 3.11), python3-gi, python3-usb, libusb-1.0-0, udev, ca-certificates, gir1.2-gtk-4.0 (>= 4.12), gir1.2-adw-1 (>= 1.5), adwaita-icon-theme, librsvg2-common, openssh-client, avahi-utils
Homepage: https://github.com/Lwb89dev/pistachioOS
Description: Copy your own game dumps to a pistachioOS console
 Drag the dumps made from your own cartridges into the window and they
 appear in the game list of the console, over the home network.
END
chmod -R u=rwX,go=rX "$root" "$work/control"
echo 2.0 > "$work/debian-binary"
pack "$work/control.tar.gz" -C "$work/control" .
pack "$work/data.tar.gz" -C "$root" .
deb="$out/pistachio-drop_${version}_all.deb"
rm -f "$deb"
(cd "$work" && ar rcD "$deb" debian-binary control.tar.gz data.tar.gz)
(cd "$out" && sha256sum "pistachio-drop_${version}_all.deb" "pistachio-drop-$version.tar.gz" | tee "pistachio-drop-$version.sha256")
