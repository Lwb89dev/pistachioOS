#!/bin/bash
# Build the pistachioOS theme on the console from ES-DE's Modern theme. Args: MODERN_DIR OUTPUT_DIR
# Modern is CC BY-NC-SA, so only our colours, scheme labels and original assets are kept in this repository.
# Modern's LICENSE and CREDITS stay in the result.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/../.." && pwd)"
ESDE_CFG="$HERE/configs/es-de"
[ -f "$1/capabilities.xml" ] || { echo "error: Modern theme not found in $1" >&2; exit 1; }
mkdir -p "$2/assets/pixel"
cp -rT "$1" "$2"

install -m 644 "$ESDE_CFG/colors.xml" "$2/colors.xml"
install -m 644 "$ESDE_CFG/theme-assets/arrow_block.svg" "$2/assets/arrow_block.svg"
install -m 644 "$ESDE_CFG/theme-assets/selection_box.svg" "$2/assets/selection_box.svg"
install -m 644 "$ESDE_CFG/theme-assets/selection_box.png" "$2/assets/selection_box.png"
install -m 644 "$ESDE_CFG/theme-assets/star-filled.svg" "$2/assets/star-filled.svg"
install -m 644 "$ESDE_CFG/theme-assets/star-unfilled.svg" "$2/assets/dark/star-unfilled.svg"
install -m 644 "$ESDE_CFG/theme-assets/star-unfilled.svg" "$2/assets/light/star-unfilled.svg"
install -m 644 "$ESDE_CFG/theme-assets/gradient.png" "$2/assets/dark/gradient.png"
install -m 644 "$ESDE_CFG/theme-assets/gradient.png" "$2/assets/light/gradient.png"
install -m 644 "$ESDE_CFG/theme-assets/pixel/arrow_block.svg" "$2/assets/pixel/arrow_block.svg"
install -m 644 "$ESDE_CFG/theme-assets/pixel/selection_box.svg" "$2/assets/pixel/selection_box.svg"
install -m 644 "$ESDE_CFG/theme-assets/pixel/selection_box.png" "$2/assets/pixel/selection_box.png"
install -m 644 "$ESDE_CFG/theme-assets/pixel/star-filled.svg" "$2/assets/pixel/star-filled.svg"
install -m 644 "$ESDE_CFG/theme-assets/pixel/star-unfilled.svg" "$2/assets/pixel/star-unfilled.svg"
install -m 644 "$ESDE_CFG/theme-assets/pixel/hd2d-dark.png" "$2/assets/pixel/hd2d-dark.png"
install -m 644 "$ESDE_CFG/theme-assets/pixel/hd2d-light.png" "$2/assets/pixel/hd2d-light.png"

python3 - "$2/capabilities.xml" "$ESDE_CFG/color_schemes.xml" "$2/theme.xml" <<'PY'
import sys
import xml.etree.ElementTree as ET

cap_path, schemes_path, theme_path = sys.argv[1:4]

# 1. Update capabilities.xml: rename theme and install all pistachioOS color schemes
cap_tree = ET.parse(cap_path)
cap_root = cap_tree.getroot()
name_el = cap_root.find("themeName")
if name_el is not None:
    name_el.text = "pistachioOS"

children = list(cap_root)
insert_idx = next((i for i, el in enumerate(children) if el.tag == "colorScheme"), len(children))
for el in list(cap_root.findall("colorScheme")):
    cap_root.remove(el)

schemes_root = ET.parse(schemes_path).getroot()
for offset, cs in enumerate(schemes_root.findall("colorScheme")):
    cap_root.insert(insert_idx + offset, cs)

ET.indent(cap_tree, space="    ")
cap_tree.write(cap_path, encoding="utf-8", xml_declaration=False)

# 2. Update theme.xml: allow per-scheme backgrounds/icons (for HD-2D Pixel) and tint gradients/stars cleanly
theme_tree = ET.parse(theme_path)
theme_root = theme_tree.getroot()

def set_child(parent, tag, text):
    el = parent.find(tag)
    if el is None:
        el = ET.SubElement(parent, tag)
    el.text = text

for img in theme_root.iter("image"):
    name = img.attrib.get("name")
    if name == "background" and img.find("path") is not None:
        set_child(img, "path", "${bgAsset}")
        set_child(img, "tile", "false")
        set_child(img, "color", "${bgTint}")
    elif name == "arrowBlock" and img.find("path") is not None:
        set_child(img, "path", "${arrowBlockAsset}")
    elif name == "selectionBox" and img.find("path") is not None:
        set_child(img, "path", "${selectionBoxAsset}")
    elif name in ("backgroundMetadataGradTop", "backgroundMetadataGradBottom") and img.find("path") is not None:
        set_child(img, "color", "${backgroundColor2}")

for rating in theme_root.iter("rating"):
    if rating.attrib.get("name") == "rating" and rating.find("filledPath") is not None:
        set_child(rating, "filledPath", "${starFilledAsset}")
        set_child(rating, "unfilledPath", "${starUnfilledAsset}")
        set_child(rating, "color", "${mainColor}")

ET.indent(theme_tree, space="    ")
theme_tree.write(theme_path, encoding="utf-8", xml_declaration=False)
PY

printf '\n## pistachioOS changes\n\nTheme name, 12 pistachio colour schemes (6 light/dark pairs, including HD-2D Pixel Art), and playful UI icons/gradients added by the pistachioOS project. Same license as the original.\n' >> "$2/CREDITS.md"
