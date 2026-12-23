#!/bin/bash
# Build the pistachioOS theme on the console from ES-DE's Modern theme. Args: MODERN_DIR OUTPUT_DIR
# Modern is CC BY-NC-SA, so only our colours are kept in this repository. Its LICENSE and CREDITS stay in the result.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/../.." && pwd)"
[ -f "$1/capabilities.xml" ] || { echo "error: Modern theme not found in $1" >&2; exit 1; }
mkdir -p "$2"
cp -rT "$1" "$2"
install -m 644 "$HERE/configs/es-de/colors.xml" "$2/colors.xml"
sed -i 's#<themeName>Modern</themeName>#<themeName>pistachioOS</themeName>#' "$2/capabilities.xml"
printf '\n## pistachioOS changes\n\nColours and theme name changed by the pistachioOS project. Same license as the original.\n' >> "$2/CREDITS.md"
