"""The theme of the admin: a few values (colors, radius, density, font, text
size) and some extra CSS, from BATON['THEME'] and from the active BatonTheme.

The values become CSS variables in a <style> of admin/base.html; the shades of
the colors (hover, subtle backgrounds, the text of links in the dark theme) are
derived from them by theme.css, so one color works in both themes.
"""
from __future__ import annotations

import re
from typing import Any

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from .config import get_config

# the *_dark: the colors of the dark theme (empty: derived from the light ones)
KEYS = (
    "primary", "accent", "primary_dark", "accent_dark", "sidebar", "sidebar_dark", "surface", "surface_dark",
    "radius", "density", "font", "font_size", "css",
)
# the colors with a version for the dark theme
COLORS = ("primary", "accent", "sidebar", "surface")

RADIUS = {"none": "0", "small": "0.25rem", "medium": "0.375rem", "large": "0.75rem"}
DENSITY = ("comfortable", "compact")
# the size of the text, of the root: everything in rem follows (spacing, fields)
FONT_SIZE = {"small": "93.75%", "medium": "100%", "large": "106.25%", "x-large": "112.5%"}

# a CSS color: a hex, a name, or a function of numbers (rgb, hsl, oklch…);
# nothing that could end the declaration or the <style>
COLOR = re.compile(r"^(#[0-9a-fA-F]{3,8}|[a-zA-Z]{3,30}|[a-z-]{3,12}\([0-9a-zA-Z.,%\s/+-]{1,80}\))$")
# a font-family list: names, quoted or not, separated by commas
FONT = re.compile(r"""^[\w\s,'".-]{1,255}$""")


def validate_color(value: str) -> None:
    if not COLOR.match(value.strip()):
        raise ValidationError(_("Enter a CSS color, e.g. #0969da or rgb(9 105 218)."))


def validate_font(value: str) -> None:
    if not FONT.match(value.strip()):
        raise ValidationError(_("Enter a list of font families, e.g. Inter, sans-serif."))


def clean(values: dict[str, Any]) -> dict[str, str]:
    """The valid values among the given ones, as strings ('' when missing or invalid)."""
    theme = {key: str(values.get(key) or "").strip() for key in KEYS}
    colors = [*COLORS, *(f"{color}_dark" for color in COLORS)]
    for key, validator in [(color, validate_color) for color in colors] + [("font", validate_font)]:
        if theme[key]:
            try:
                validator(theme[key])
            except ValidationError:
                theme[key] = ""
    # a color of the dark theme only with its light one: the light theme would have none
    for color in COLORS:
        if not theme[color]:
            theme[f"{color}_dark"] = ""
    if theme["radius"] not in RADIUS:
        theme["radius"] = ""
    if theme["density"] not in DENSITY:
        theme["density"] = ""
    if theme["font_size"] not in FONT_SIZE:
        theme["font_size"] = ""
    return theme


def settings_theme() -> dict[str, Any]:
    """BATON['THEME'], with the keys of the model (PRIMARY -> primary)."""
    values = get_config("THEME") or {}
    return {key.lower(): value for key, value in values.items()}


def get_theme(edited: Any = None, editing: bool = False) -> dict[str, str]:
    """BATON['THEME'], each value replaced by the one of the active BatonTheme if it
    has it; while a theme is edited (editing), by the ones of that theme (edited,
    None when it is a new one), whether active or not."""
    from .models import BatonTheme

    values = settings_theme()
    active = edited if editing else BatonTheme.objects.filter(active=True).first()
    if active is not None:
        for key in KEYS:
            value = getattr(active, key)
            if value:
                values[key] = value
    return clean(values)


def theme_css(theme: dict[str, str]) -> str:
    """The <style> of a theme: its variables, then its extra CSS."""
    return theme_variables_css(theme) + theme_extra_css(theme)


def theme_extra_css(theme: dict[str, str]) -> str:
    # the extra CSS is written by the staff, but it must not close the <style>
    return theme["css"].replace("</", "<\\/")


def theme_variables_css(theme: dict[str, str]) -> str:
    """The variables of a theme (its colors, radius, font, text size), as CSS."""
    variables = []
    if theme["primary"]:
        variables.append(f"--baton-theme-primary: {theme['primary']};")
    if theme["accent"]:
        variables.append(f"--baton-theme-accent: {theme['accent']};")
    # the sidebar in the dark theme: its own color, or theme.css darkens the light one
    if theme["sidebar"]:
        variables.append(f"--baton-theme-sidebar: {theme['sidebar']};")
    if theme["sidebar_dark"]:
        variables.append(f"--baton-theme-sidebar-dark: {theme['sidebar_dark']};")
    # the boxes: the same, theme.css darkens the light one for the dark theme
    if theme["surface"]:
        variables.append(f"--baton-theme-surface: {theme['surface']};")
    if theme["surface_dark"]:
        variables.append(f"--baton-theme-surface-dark: {theme['surface_dark']};")
    if theme["radius"]:
        variables.append(f"--baton-radius: {RADIUS[theme['radius']]};")
    if theme["font"]:
        variables.append(f"--baton-font-sans: {theme['font']};")
    if theme["font_size"]:
        variables.append(f"--baton-font-size: {FONT_SIZE[theme['font_size']]};")
    css = f":root {{ {' '.join(variables)} }}\n" if variables else ""
    # the colors of the dark theme, when given: theme.css derives their shades the same way
    dark = [f"--baton-theme-{color}: {theme[f'{color}_dark']};" for color in ("primary", "accent") if theme[f"{color}_dark"]]
    if dark:
        css += f":root[data-theme='dark'] {{ {' '.join(dark)} }}\n"
    return css
