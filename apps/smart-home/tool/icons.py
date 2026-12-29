"""Makes assets/fonts/Icons.ttf and lib/icons.dart: only the icons this app uses, a few kilobytes instead of four megabytes.

Needs fonttools and a copy of the Flutter package fluentui_system_icons:
    python tool/icons.py ~/.pub-cache/hosted/pub.dev/fluentui_system_icons-1.1.273
To add an icon, add its Fluent name to ICONS and run it again. The icons are by Microsoft, under the MIT licence.
"""
import re
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

APP = Path(__file__).resolve().parent.parent
ICONS = {
    "home": "home_24_regular", "homeOn": "home_24_filled", "clock": "clock_24_regular", "clockOn": "clock_24_filled", "plus": "add_circle_24_regular",
    "plusOn": "add_circle_24_filled", "bell": "alert_24_regular", "bellOn": "alert_24_filled", "person": "person_24_regular", "personOn": "person_24_filled",
    "back": "chevron_left_24_regular", "next": "chevron_right_24_regular", "close": "dismiss_24_regular", "minus": "subtract_24_regular", "add": "add_24_regular",
    "settings": "settings_24_regular", "light": "lightbulb_24_regular", "power": "power_24_regular", "plug": "plug_connected_24_regular", "cool": "weather_snowflake_24_regular",
    "dry": "drop_24_regular", "fan": "weather_squalls_24_regular", "curtain": "window_24_regular", "locked": "lock_closed_24_regular", "unlocked": "lock_open_24_regular",
    "temperature": "temperature_24_regular", "gauge": "gauge_24_regular", "camera": "video_24_regular", "cameraOff": "video_off_24_regular", "night": "weather_moon_24_regular",
    "leave": "person_walking_24_regular", "good": "checkmark_circle_24_regular", "warning": "warning_24_regular", "question": "question_circle_24_regular",
    "bad": "dismiss_circle_24_regular", "work": "wrench_24_regular", "delete": "delete_24_regular", "flash": "flash_24_regular", "offline": "wifi_off_24_regular",
    "textSize": "text_font_size_24_regular", "language": "local_language_24_regular", "theme": "dark_theme_24_regular", "search": "search_24_regular",
    "document": "document_24_regular", "info": "info_24_regular", "router": "router_24_regular", "check": "checkmark_24_regular", "movie": "tv_24_regular",
    "edit": "edit_24_regular", "sun": "weather_sunny_24_regular",
}


def main(package):
    source = (package / "lib/src/fluent_icons.dart").read_text()
    points = {}
    for name in ICONS.values():
        m = re.search(rf"\b{name}\b\s*=\s*(?:const\s+)?IconData\(\s*(0x[0-9a-fA-F]+|\d+)", source)
        if not m:
            sys.exit(f"no icon called {name}")
        points[name] = int(m[1], 0)
    lines = []
    for style, family, file in (("regular", "AppIcons", "Icons.ttf"), ("filled", "AppIconsOn", "IconsOn.ttf")):
        mine = {k: v for k, v in ICONS.items() if v.endswith(style)}
        font = TTFont(package / f"lib/fonts/FluentSystemIcons-{style.capitalize()}.ttf")
        cutter = subset.Subsetter(subset.Options(layout_features=[], notdef_outline=True))
        cutter.populate(unicodes=[points[v] for v in mine.values()])
        cutter.subset(font)
        for glyph in font.getGlyphOrder():  # The drawing must start where it is drawn, or it lands left of the middle.
            font["glyf"][glyph].recalcBounds(font["glyf"])
            width, _ = font["hmtx"][glyph]
            font["hmtx"][glyph] = (width, getattr(font["glyf"][glyph], "xMin", 0))
        font.save(APP / "assets/fonts" / file)
        lines += [f"  static const {k} = IconData({points[v]:#x}, fontFamily: '{family}');" for k, v in mine.items()]
    (APP / "lib/icons.dart").write_text("import 'package:flutter/widgets.dart';\n\n/// Made by tool/icons.py. Fluent UI System Icons by Microsoft, MIT licence.\nabstract final class Ic {\n" + "\n".join(sorted(lines)) + "\n}\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]).expanduser())
