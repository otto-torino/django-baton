"""Inline Lucide icons.

The sprite (baton/icons/lucide.svg) is vendored at build time from the
lucide-static npm package. Icons are inlined in the markup, so the page needs
no icon font and no extra request, and only the icons in use reach the browser.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from django.utils.html import escape
from django.utils.safestring import SafeString, mark_safe

SPRITE = Path(__file__).parent / "icons" / "lucide.svg"
FALLBACK = "circle-dashed"

_SYMBOL = re.compile(r'<symbol id="([^"]+)"[^>]*>(.*?)</symbol>', re.S)

# Material Symbols names used by Baton < 6 menus, mapped onto Lucide, so an
# existing MENU keeps meaningful icons. Any other name is tried as is (with
# underscores turned into dashes) before falling back.
ALIASES: dict[str, str] = {
    "account_circle": "circle-user",
    "add": "plus",
    "article": "file-text",
    "breaking_news": "newspaper",
    "breaking_news_alt_1": "newspaper",
    "build": "wrench",
    "category": "shapes",
    "dashboard": "layout-dashboard",
    "delete": "trash-2",
    "description": "file-text",
    "edit": "pencil",
    "event": "calendar",
    "folder": "folder",
    "group": "users",
    "groups": "users",
    "help": "circle-help",
    "home": "house",
    "image": "image",
    "label": "tag",
    "language": "globe",
    "link": "link",
    "list": "list",
    "local_offer": "tag",
    "mail": "mail",
    "manage_accounts": "user-cog",
    "people": "users",
    "person": "user",
    "photo": "image",
    "photo_library": "images",
    "public": "globe",
    "receipt": "receipt",
    "schedule": "clock",
    "search": "search",
    "security": "shield",
    "settings": "settings",
    "shopping_cart": "shopping-cart",
    "store": "store",
    "supervisor_account": "users",
    "tag": "tag",
    "video_library": "video",
    "videocam": "video",
}


# Font Awesome names of the Baton 4 menus ("fa fa-user", "fa-solid fa-gear"):
# the icon is the last fa-* class, its name tried as a Lucide one (many are the
# same: user, users, link, book, calendar…), these where they differ.
FONT_AWESOME_ALIASES: dict[str, str] = {
    "bars": "menu",
    "bullhorn": "megaphone",
    "cog": "settings",
    "cogs": "settings",
    "computer": "monitor",
    "edit": "pencil",
    "envelope": "mail",
    "file-alt": "file-text",
    "file-lines": "file-text",
    "gear": "settings",
    "gears": "settings",
    "home": "house",
    "language": "languages",
    "location-dot": "map-pin",
    "map-location-dot": "map-pinned",
    "map-marker": "map-pin",
    "map-marker-alt": "map-pin",
    "mountain-sun": "mountain-snow",
    "pen": "pencil",
    "share-alt": "share-2",
    "share-nodes": "share-2",
    "sign-out": "log-out",
    "sliders-h": "sliders-horizontal",
    "tachometer-alt": "gauge",
    "trash": "trash-2",
    "trash-alt": "trash-2",
    "tree": "trees",
    "user-circle": "circle-user",
    "user-group": "users-round",
}

_FONT_AWESOME = re.compile(r"(?:^|\s)fa-([a-z0-9-]+)\s*$")

_ALIAS = re.compile(r'^<use href="#([^"]+)"\s*/>$')


@lru_cache(maxsize=1)
def _symbols() -> dict[str, str]:
    try:
        text = SPRITE.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    symbols = {name: " ".join(body.split()) for name, body in _SYMBOL.findall(text)}
    # some symbols are aliases of others (<use href="#other"/>): an inline svg
    # cannot point to a symbol that is not in the page, so take its drawing
    for name, body in symbols.items():
        target = body
        for _ in range(5):
            match = _ALIAS.match(target)
            if not match or match.group(1) not in symbols:
                break
            target = symbols[match.group(1)]
        symbols[name] = target
    return symbols


def resolve_icon(name: str | None) -> str:
    """The Lucide name to use for a (possibly Material, Font Awesome or unknown) icon name."""
    symbols = _symbols()
    if name:
        candidates = [name, ALIASES.get(name, ""), name.replace("_", "-")]
        font_awesome = _FONT_AWESOME.search(name.strip())
        if font_awesome:
            fa_name = font_awesome.group(1)
            candidates += [FONT_AWESOME_ALIASES.get(fa_name, ""), fa_name]
        for candidate in candidates:
            if candidate and candidate in symbols:
                return candidate
    return FALLBACK


# the icons that point somewhere: mirrored in a right-to-left page (.b-icon-flip)
DIRECTIONAL = frozenset({
    "chevron-left", "chevron-right", "chevrons-left", "chevrons-right",
    "arrow-left", "arrow-right", "panel-left-close", "panel-left-open",
    "log-out", "log-in", "undo-2", "redo-2", "external-link",
})


def render_icon(name: str | None, css_class: str = "", label: str | None = None) -> SafeString:
    """An inline svg for the icon, decorative unless a label is given."""
    resolved = resolve_icon(name)
    body = _symbols().get(resolved, "")
    classes = " ".join(filter(None, ["b-icon", "b-icon-flip" if resolved in DIRECTIONAL else "", css_class]))
    if label:
        a11y = f'role="img" aria-label="{escape(label)}"'
    else:
        a11y = 'aria-hidden="true"'
    return mark_safe(f'<svg class="{escape(classes)}" viewBox="0 0 24 24" {a11y}>{body}</svg>')
