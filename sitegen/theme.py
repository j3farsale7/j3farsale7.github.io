"""Site colours from the [colors] section of site.toml.

The build turns the colours into a small stylesheet (theme.<hash>.css) that is
loaded after style.css and overrides its CSS variables. A separate file is used
because the Content-Security-Policy does not allow inline styles.

Every colour pair that carries text is checked against the WCAG 2 contrast
ratio. A pair below 4.5:1 (level AA for normal text) is reported as a warning so
that a hard-to-read choice is noticed before it goes live.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# site.toml key -> CSS variable used by static/style.css
VARIABLES = {
    "accent": "--accent",
    "accent_text": "--accent-fg",
    "accent_soft": "--accent-soft",
    "background": "--bg",
    "background_soft": "--bg-soft",
    "text": "--fg",
    "text_muted": "--fg-muted",
    "border": "--border",
    "code_background": "--code-bg",
}

# Must match the defaults at the top of static/style.css.
DEFAULT_LIGHT = {
    "accent": "#0b6e6e",
    "accent_text": "#ffffff",
    "accent_soft": "#e3f2f1",
    "background": "#ffffff",
    "background_soft": "#f4f6f8",
    "text": "#1b1f24",
    "text_muted": "#57606a",
    "border": "#d8dee4",
    "code_background": "#f1f3f5",
}
DEFAULT_DARK = {
    "accent": "#3fb6b2",
    "accent_text": "#0f1419",
    "accent_soft": "#15302f",
    "background": "#0f1419",
    "background_soft": "#161c22",
    "text": "#e6edf3",
    "text_muted": "#9aa5b1",
    "border": "#2d3640",
    "code_background": "#1b2229",
}

# (foreground, background, what it is) pairs that carry text.
TEXT_PAIRS = [
    ("text", "background", "body text"),
    ("text_muted", "background", "secondary text"),
    ("text_muted", "background_soft", "secondary text on panels"),
    ("accent", "background", "links"),
    ("accent_text", "accent", "text on buttons"),
]
AA = 4.5
HEX_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


@dataclass
class Theme:
    light: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_LIGHT))
    dark: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_DARK))
    dark_mode: bool = True


def _expand(hex_color: str) -> str:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return "#" + h.lower()


def luminance(hex_color: str) -> float:
    h = _expand(hex_color).lstrip("#")
    channels = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def load_theme(data: object, problems: list[str]) -> Theme:
    """Read the [colors] table. Problems are appended to `problems`."""
    theme = Theme()
    if data is None:
        return theme
    where = "site.toml [colors]"
    if not isinstance(data, dict):
        problems.append(f"{where}: must be a table")
        return theme

    def read(table: dict, target: dict[str, str], w: str, extra: set[str]) -> None:
        for key, value in table.items():
            if key in extra:
                continue
            if key not in VARIABLES:
                problems.append(f"{w}: unknown colour '{key}' (known: {', '.join(VARIABLES)})")
            elif not isinstance(value, str) or not HEX_RE.match(value):
                problems.append(f"{w}: {key} = {value!r} must be a hex colour such as \"#0b6e6e\"")
            else:
                target[key] = _expand(value)

    read(data, theme.light, where, {"dark", "dark_mode"})
    dark_mode = data.get("dark_mode", True)
    if not isinstance(dark_mode, bool):
        problems.append(f"{where}: dark_mode must be true or false")
        dark_mode = True
    theme.dark_mode = dark_mode
    dark = data.get("dark", {})
    if not isinstance(dark, dict):
        problems.append(f"{where}.dark: must be a table")
    else:
        read(dark, theme.dark, f"{where}.dark", set())
    return theme


def contrast_warnings(theme: Theme) -> list[str]:
    warnings = []
    modes = [("light", theme.light)] + ([("dark", theme.dark)] if theme.dark_mode else [])
    for mode, colors in modes:
        for fg, bg, what in TEXT_PAIRS:
            ratio = contrast(colors[fg], colors[bg])
            if ratio < AA:
                warnings.append(
                    f"{mode} mode: {what} ({fg} {colors[fg]} on {bg} {colors[bg]}) has contrast "
                    f"{ratio:.2f}:1, below the {AA}:1 needed to be easy to read"
                )
    return warnings


def _block(colors: dict[str, str]) -> str:
    return "".join(f"  {VARIABLES[k]}: {colors[k]};\n" for k in VARIABLES)


def stylesheet(theme: Theme) -> str:
    """CSS that sets every colour variable for light and dark mode."""
    css = "/* Generated from the [colors] section of site.toml. Edit that, not this. */\n"
    css += ":root {\n" + _block(theme.light) + "}\n"
    if theme.dark_mode:
        css += "@media (prefers-color-scheme: dark) {\n:root {\n" + _block(theme.dark) + "}\n}\n"
    else:
        # Always light, even when the visitor's system is in dark mode.
        css += ":root { color-scheme: light; }\n"
        css += "@media (prefers-color-scheme: dark) {\n:root {\n" + _block(theme.light) + "  --shadow: 0 1px 2px rgba(27, 31, 36, 0.06), 0 4px 16px rgba(27, 31, 36, 0.06);\n}\n}\n"
    return css


def favicon(theme: Theme, template: str) -> str:
    """The favicon in the accent colour (template uses the default accent)."""
    return template.replace(DEFAULT_LIGHT["accent"], theme.light["accent"]).replace(
        "#ffffff", theme.light["accent_text"]
    )
