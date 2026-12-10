"""App color themes (the 'white' parts of the app: background, panels, text).

`current` is one shared dict that every part of the UI reads when it draws.
apply() changes it in place, so already-imported references stay valid.
"""

import re

from .wallpapers import _rgb, mix

FIXED = {"accent": "#3F7468", "help": "#B3412F"}

# id -> (label, colors)
THEMES = {
    "light": ("Light", {"bg": "#F4F2EE", "panel": "#FFFFFF", "ink": "#2B2F36",
                        "muted": "#6B7280", "line": "#E4E2DD"}),
    "dark": ("Dark", {"bg": "#16181D", "panel": "#23262D", "ink": "#ECEDEF",
                      "muted": "#9AA0AA", "line": "#353943"}),
    "cream": ("Cream", {"bg": "#F4ECDD", "panel": "#FFF9F0", "ink": "#3A332B",
                        "muted": "#7D7366", "line": "#E6D9C3"}),
    "mint": ("Mint", {"bg": "#E5F3EC", "panel": "#F6FFFA", "ink": "#22332B",
                      "muted": "#5E7268", "line": "#CFE4D8"}),
    "lavender": ("Lavender", {"bg": "#ECE8F7", "panel": "#FAF8FF", "ink": "#2E2A3B",
                              "muted": "#6E6880", "line": "#DAD3EC"}),
    "rose": ("Rose", {"bg": "#F8E9ED", "panel": "#FFF8FA", "ink": "#3A2A2F",
                      "muted": "#7F6970", "line": "#ECD3DA"}),
    "midnight": ("Midnight", {"bg": "#111827", "panel": "#1C2639", "ink": "#E6ECF5",
                              "muted": "#93A0B8", "line": "#2D3953"}),
}

_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def is_dark(color: str) -> bool:
    r, g, b = _rgb(color)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255 < 0.5


def _luminance(color: str) -> float:
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = _rgb(color)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a: str, b: str) -> float:
    """WCAG contrast ratio (1 to 21). 4.5+ is comfortable for normal text."""
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def from_color(color: str) -> dict:
    """Build a full theme around one color the user picked, keeping text readable."""
    ink = max(("#16181D", "#000000", "#FFFFFF"), key=lambda c: contrast(c, color))
    light_text = ink == "#FFFFFF"  # dark picked color
    muted = mix(ink, color, 0.3)
    if contrast(muted, color) < 3:
        muted = mix(ink, color, 0.15)
    return {
        "bg": mix(color, "#000000", 0.3 if light_text else 0.06),
        "panel": color,
        "ink": ink,
        "muted": muted,
        "line": mix(color, ink, 0.18),
    }


def build(theme_id: str, color: str | None = None) -> dict:
    if theme_id == "custom" and color and _HEX.match(color):
        colors = from_color(color.upper())
    else:
        colors = THEMES.get(theme_id, THEMES["light"])[1]
    out = dict(colors)
    out["hover"] = mix(out["panel"], out["ink"], 0.07)
    out["dark"] = is_dark(out["panel"])
    out.update(FIXED)
    return out


current: dict = {}


def apply(theme_id: str = "light", color: str | None = None) -> dict:
    current.clear()
    current.update(build(theme_id, color))
    return current


apply("light")
