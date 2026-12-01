"""The data of the command palette (⌘K): where the user can go, what they can add,
what they changed lately. The commands (theme, sidebar, log out) are the JS's.
"""
from __future__ import annotations

from typing import Any, TypedDict

from django.contrib.admin.models import DELETION, LogEntry
from django.http import HttpRequest
from django.urls import NoReverseMatch, reverse
from django.utils.text import capfirst
from django.utils.translation import gettext as _

from .config import get_config
from .icons import render_icon
from .menu import DEFAULT_ICONS, Voice, _active_voices, _path_without_language, app_list, url_icons

RECENT = 8


class PaletteItem(TypedDict, total=False):
    group: str  # pages | add | recent
    label: str
    detail: str
    url: str
    icon: str  # an inline svg
    keywords: str


class PaletteData(TypedDict):
    items: list[PaletteItem]
    search: dict[str, Any] | None
    links: dict[str, str]


def _menu_pages(voices: list[Voice], parent: str = "") -> list[tuple[Voice, str]]:
    """The voices of the menu that lead somewhere, with the label of their parent."""
    pages: list[tuple[Voice, str]] = []
    for voice in voices:
        label = str(voice.get("label") or "")
        if voice.get("type") != "title" and voice.get("url"):
            pages.append((voice, parent))
        pages.extend(_menu_pages(voice.get("children", []) or [], label or parent))
    return pages


def palette_data(request: HttpRequest) -> PaletteData:
    items: list[PaletteItem] = []
    # urls compared without the language prefix of i18n_patterns: a free voice
    # of the menu may point to a changelist without it
    seen: set[str] = set()
    # the icon of each changelist, for its recent objects
    icons: dict[str, str] = {}
    norm = _path_without_language

    for voice, parent in _menu_pages(_active_voices(request)):
        url = str(voice["url"])
        if url.startswith("javascript:") or norm(url) in seen:
            continue
        seen.add(norm(url))
        icon = render_icon(voice.get("icon") or DEFAULT_ICONS.get(str(voice.get("type")), "link-2"))
        icons[norm(url)] = icon
        items.append({"group": "pages", "label": str(voice["label"]), "detail": parent, "url": url, "icon": icon})

    for app in app_list(request):
        for model in app.get("models", []):
            changelist = model.get("admin_url")
            model_icon: str = icons.get(norm(changelist or "")) or render_icon(url_icons(request).get(norm(changelist or "")) or "table-2")
            if changelist and norm(changelist) not in seen:
                seen.add(norm(changelist))
                icons[norm(changelist)] = model_icon
                items.append({
                    "group": "pages",
                    "label": str(model.get("name", "")),
                    "detail": str(app.get("name", "")),
                    "url": changelist,
                    "icon": model_icon,
                })
            add_url = model.get("add_url")
            model_class = model.get("model")
            if add_url and model_class is not None:
                name = str(model_class._meta.verbose_name)
                items.append({
                    "group": "add",
                    "label": _("Add %(name)s") % {"name": name},
                    "detail": str(app.get("name", "")),
                    "url": add_url,
                    "icon": render_icon("plus"),
                    "keywords": f"{name} new create",
                })

    # the objects the user changed lately (an anonymous user has none)
    user_pk = request.user.pk
    entries = (
        LogEntry.objects.filter(user_id=user_pk)
        .exclude(action_flag=DELETION)
        .select_related("content_type")
        .order_by("-action_time")[:40]
        if user_pk is not None
        else LogEntry.objects.none()
    )
    recent: set[tuple[int | None, str | None]] = set()
    for entry in entries:
        key = (entry.content_type_id, entry.object_id)
        if key in recent:
            continue
        admin_url = entry.get_admin_url()
        if not admin_url:
            continue
        recent.add(key)
        changelist = next((page for page in icons if norm(admin_url).startswith(page)), "")
        items.append({
            "group": "recent",
            "label": entry.object_repr,
            "detail": str(capfirst(entry.content_type.name)) if entry.content_type else "",
            "url": admin_url,
            "icon": icons.get(changelist, render_icon("history")),
        })
        if len(recent) >= RECENT:
            break

    links: dict[str, str] = {}
    try:
        links["passwordChange"] = reverse("admin:password_change")
    except NoReverseMatch:
        pass
    search = get_config("SEARCH_FIELD") or None
    return {"items": items, "search": search, "links": links}
