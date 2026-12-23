#!/bin/sh
# Add Pistachio Drop to this user's app menu, or take it out again: install.sh [remove]
# The app keeps running from this folder. Nothing is installed system-wide.
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
id=io.github.lwb89dev.PistachioDrop
data="${XDG_DATA_HOME:-$HOME/.local/share}"
entry="$data/applications/$id.desktop"
icon="$data/icons/hicolor/scalable/apps/$id.svg"
if [ "${1:-}" = remove ]; then
    rm -f "$entry" "$icon"
    echo "removed"
    exit 0
fi
mkdir -p "$(dirname "$entry")" "$(dirname "$icon")"
cp "$here/icons/hicolor/scalable/apps/$id.svg" "$icon"
cat > "$entry" <<END
[Desktop Entry]
Type=Application
Name=Pistachio Drop
Comment=Copy your own game dumps to the pistachioOS console
Comment[it]=Copia i tuoi giochi sulla console pistachioOS
Exec="$here/pistachio-drop" %F
Icon=$id
Categories=Game;
Terminal=false
END
echo "installed: look for Pistachio Drop in the app menu"
