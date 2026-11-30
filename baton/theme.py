"""The theme of the admin: a few values (colors, radius, density, font) and some
extra CSS, from BATON['THEME'] and from the active BatonTheme.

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

KEYS = ("primary", "accent", "radius", "density", "font", "css")

RADIUS = {"none": "0", "small": "0.25rem", "medium": "0.375rem", "large": "0.75rem"}
DENSITY = ("comfortable", "compact")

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
    for key, validator in (("primary", validate_color), ("accent", validate_color), ("font", validate_font)):
        if theme[key]:
            try:
                validator(theme[key])
            except ValidationError:
                theme[key] = ""
    if theme["radius"] not in RADIUS:
        theme["radius"] = ""
    if theme["density"] not in DENSITY:
        theme["density"] = ""
    return theme


def settings_theme() -> dict[str, Any]:
    """BATON['THEME'], with the keys of the model (PRIMARY -> primary)."""
    values = get_config("THEME") or {}
    return {key.lower(): value for key, value in values.items()}


def get_theme() -> dict[str, str]:
    """BATON['THEME'], each value replaced by the one of the active BatonTheme if it has it."""
    from .models import BatonTheme

    values = settings_theme()
    active = BatonTheme.objects.filter(active=True).first()
    if active is not None:
        for key in KEYS:
            value = getattr(active, key)
            if value:
                values[key] = value
    return clean(values)


def theme_css(theme: dict[str, str]) -> str:
    """The <style> of a theme: its variables, then its extra CSS."""
    variables = []
    if theme["primary"]:
        variables.append(f"--baton-theme-primary: {theme['primary']};")
    if theme["accent"]:
        variables.append(f"--baton-theme-accent: {theme['accent']};")
    if theme["radius"]:
        variables.append(f"--baton-radius: {RADIUS[theme['radius']]};")
    if theme["font"]:
        variables.append(f"--baton-font-sans: {theme['font']};")
    css = f":root {{ {' '.join(variables)} }}\n" if variables else ""
    # the extra CSS is written by the staff, but it must not close the <style>
    css += theme["css"].replace("</", "<\\/")
    return css
