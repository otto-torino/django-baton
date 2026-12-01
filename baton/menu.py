"""The sidebar menu: BATON['MENU'], or the apps of the admin when it is unset.

MenuBuilder resolves the configured voices for a request (only what the user
may see) into plain dicts. The same structure feeds the sidebar template and
the JSON of GetAppListJsonView. Each voice:

    type: title | app | model | free
    label, icon, url (absent for titles and apps without one)
    re: an optional regex marking a free voice active
    defaultOpen: bool, children: [voices]
    active: bool, the voice or one of its children is the current page
"""
from __future__ import annotations

import re
from typing import Any

from django.conf import settings
from django.contrib.admin import site
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpRequest
from django.utils import translation
from django.urls import NoReverseMatch, reverse
from django.utils.text import slugify
from django.utils.translation import get_language_from_path

from .config import get_config

Voice = dict[str, Any]


def _path_without_language(path: str) -> str:
    """The path without the i18n_patterns language prefix, if any."""
    if not getattr(settings, "USE_I18N", False):
        return path
    language = get_language_from_path(path)
    if language and path.startswith(f"/{language}/"):
        return path[len(language) + 1 :]
    return path


def app_list(request: HttpRequest) -> list[dict[str, Any]]:
    """The apps and models of the admin the user can see, once per request."""
    cached = getattr(request, "_baton_app_list", None)
    if cached is None:
        cached = site.get_app_list(request)
        setattr(request, "_baton_app_list", cached)
    return cached


class MenuBuilder:
    def __init__(self, request: HttpRequest) -> None:
        self.request = request
        self.app_list = app_list(request)
        self.apps_dict = self.create_app_list_dict()

    # building

    def build(self) -> list[Voice]:
        items = get_config("MENU")
        if not items:
            return self.get_default_voices()
        voices: list[Voice] = []
        for item in items:
            self.add_voice(voices, item)
        return voices

    def add_voice(self, voices: list[Voice], item: dict[str, Any]) -> None:
        voice = None
        if item.get("type") == "title":
            voice = self.get_title_voice(item)
        elif item.get("type") == "app":
            voice = self.get_app_voice(item)
        elif item.get("type") == "model":
            voice = self.get_app_model_voice(item)
        elif item.get("type") == "free":
            voice = self.get_free_voice(item)
        if voice:
            voices.append(voice)

    def _children(self, item: dict[str, Any]) -> list[Voice]:
        children: list[Voice] = []
        for child in item.get("children", []) or []:
            self.add_voice(children, child)
        return children

    def _visible(self, item: dict[str, Any]) -> bool:
        if item.get("perms", None):
            return self.check_user_permission(item.get("perms", []))
        if item.get("apps", None):
            return self.check_apps_permission(item.get("apps", []))
        return True

    def get_title_voice(self, item: dict[str, Any]) -> Voice | None:
        if not self._visible(item):
            return None
        return {
            "type": "title",
            "label": item.get("label", ""),
            "icon": item.get("icon", None),
            "defaultOpen": item.get("default_open", False),
            "children": self._children(item),
        }

    def get_free_voice(self, item: dict[str, Any]) -> Voice | None:
        if not self._visible(item):
            return None
        return {
            "type": "free",
            "label": item.get("label", ""),
            "icon": item.get("icon", None),
            "url": item.get("url", None),
            "re": item.get("re", None),
            "defaultOpen": item.get("default_open", False),
            "children": self._children(item),
        }

    def get_app_voice(self, item: dict[str, Any]) -> Voice | None:
        app_name = item.get("name")
        if app_name is None:
            raise ImproperlyConfigured("App menu voices must have a name key")
        if not self.check_apps_permission([app_name]):
            return None
        children: list[Voice] = []
        if item.get("models", None) is None:
            for model in self.apps_dict[app_name]["models"].values():
                children.append({"type": "model", "label": model.get("name", ""), "url": model.get("admin_url", "")})
        else:
            for model_item in item.get("models", []):
                voice = self.get_model_voice(app_name, model_item)
                if voice:
                    children.append(voice)
        return {
            "type": "app",
            # without a label, the name of the app (its verbose_name, translated)
            "label": item.get("label") or self.apps_dict[app_name]["name"],
            "icon": item.get("icon", None),
            "defaultOpen": item.get("default_open", False),
            "children": children,
        }

    def get_app_model_voice(self, app_model_item: dict[str, Any]) -> Voice | None:
        if app_model_item.get("name", None) is None:
            raise ImproperlyConfigured("Model menu voices must have a name key")
        app = app_model_item.get("app")
        if app is None:
            raise ImproperlyConfigured("Model menu voices must have an app key")
        return self.get_model_voice(app, app_model_item)

    def get_model_voice(self, app: str, model_item: dict[str, Any]) -> Voice | None:
        name = model_item.get("name")
        if name is None:
            raise ImproperlyConfigured("Model menu voices must have a name key")
        if not self.check_model_permission(app, name):
            return None
        model = self.apps_dict[app]["models"][name]
        return {
            "type": "model",
            # without a label, the name of the model (its verbose_name_plural, translated)
            "label": model_item.get("label") or model.get("name", ""),
            "icon": model_item.get("icon", None),
            "url": model["admin_url"],
        }

    def get_default_voices(self) -> list[Voice]:
        """The apps of the admin and their models, when MENU is not set."""
        voices = []
        for app in self.app_list:
            children = [
                {"type": "model", "label": model.get("name", ""), "url": model.get("admin_url", "")}
                for model in app.get("models", [])
            ]
            voices.append({"type": "app", "label": app.get("name", ""), "url": app.get("app_url", ""), "children": children})
        return voices

    # permissions

    def create_app_list_dict(self) -> dict[str, Any]:
        d = {}
        for app in self.app_list:
            models = {str(model.get("object_name", "")).lower(): model for model in app.get("models", [])}
            d[str(app.get("app_label", "")).lower()] = {
                "name": app.get("name", ""),
                "app_url": app.get("app_url", ""),
                "app_label": app.get("app_label"),
                "models": models,
            }
        return d

    def check_user_permission(self, perms: list[str]) -> bool:
        return any(self.request.user.has_perm(perm) for perm in perms)

    def check_apps_permission(self, apps: list[str]) -> bool:
        """app_list lists only the apps the user can view."""
        return any(app in self.apps_dict for app in apps)

    def check_model_permission(self, app: str, model: str) -> bool:
        return bool(self.apps_dict.get(app, False)) and model in self.apps_dict[app]["models"]


def is_voice_active(voice: Voice, path: str) -> bool:
    """Whether a voice (not its children) points to the current page."""
    bare = _path_without_language(path)
    pattern = voice.get("re")
    if pattern:
        try:
            return bool(re.search(pattern, bare) or re.search(pattern, path))
        except re.error:
            return False
    url = voice.get("url")
    if not url or not isinstance(url, str) or not url.startswith("/"):
        return False
    if url.rstrip("/") in ("", "/admin") or url == _admin_index_url(path):
        # the index is active on itself only, not on every admin page
        return path == url or bare == url
    return path.startswith(url) or bare.startswith(url)


def _admin_index_url(path: str) -> str:
    from django.urls import reverse

    try:
        return reverse("admin:index")
    except Exception:
        return ""


def mark_active(voices: list[Voice], path: str) -> bool:
    """Set `active` on the voices of the current page and on their ancestors."""
    any_active = False
    for voice in voices:
        children_active = mark_active(voice.get("children", []) or [], path)
        voice["active"] = children_active or is_voice_active(voice, path)
        voice["open"] = voice["active"] or bool(voice.get("defaultOpen"))
        any_active = any_active or voice["active"]
    return any_active


def group_by_title(voices: list[Voice]) -> list[Voice]:
    """Sections for the sidebar.

    A title without children heads the voices that follow it, up to the next
    title (as in Baton 5); a title with children is a section of its own. The
    voices before the first title make a section without heading.
    """
    sections: list[Voice] = []
    current: Voice | None = None
    for voice in voices:
        if voice["type"] == "title":
            current = {**voice, "items": list(voice.get("children", []) or [])}
            # the key of its open state, remembered by the browser
            # (from the untranslated label: the same in every language)
            with translation.override(None):
                label = str(voice.get("label") or "")
            current["key"] = slugify(label) or f"section-{len(sections)}"
            sections.append(current)
            if current["items"]:
                # it has its own voices: open as default_open says, and what
                # follows does not belong to it
                current = None
            else:
                # it heads the voices that follow: open, as they always showed
                current["open"] = True
            continue
        if current is None:
            current = {"type": "section", "label": "", "icon": None, "items": [], "active": False, "open": True}
            sections.append(current)
        current["items"].append(voice)
        current["active"] = current.get("active") or voice.get("active", False)
    # the section of the current page is open
    for section in sections:
        section["open"] = bool(section.get("open") or section.get("active"))
    return sections


def _active_voices(request: HttpRequest) -> list[Voice]:
    """The voices of the menu, with the active ones marked, once per request."""
    cached = getattr(request, "_baton_menu", None)
    if cached is None:
        cached = MenuBuilder(request).build()
        mark_active(cached, request.path)
        setattr(request, "_baton_menu", cached)
    return cached


def sidebar_menu(request: HttpRequest) -> list[Voice]:
    return group_by_title(_active_voices(request))


# the icon of a voice without one, as the sidebar shows it
DEFAULT_ICONS = {"app": "folder", "model": "table-2", "free": "link-2"}

# Baton's own models: an icon of their own where MENU gives none
MODEL_ICONS = {"baton.batontheme": "palette", "baton.history": "history"}


def _changelist_path(app_label: str, model_name: str) -> str:
    try:
        return _path_without_language(reverse(f"{site.name}:{app_label}_{model_name}_changelist"))
    except NoReverseMatch:
        return ""


def model_icon(request: HttpRequest, opts: Any) -> str:
    """The icon of a model, for its list and its objects alike: the one of its
    list in the menu, else Baton's own for its models, else the one of the models."""
    path = _changelist_path(opts.app_label, opts.model_name)
    return url_icons(request).get(path) or MODEL_ICONS.get(opts.label_lower) or DEFAULT_ICONS["model"]


def page_icon(request: HttpRequest) -> str | None:
    """The icon of the menu voice of the current page.

    The icon set in MENU, or the one the sidebar shows for its type; a nested
    voice without an icon takes the one of the voice holding it.
    """

    def find(voices: list[Voice], parent: Voice | None) -> tuple[Voice, Voice | None] | None:
        for voice in voices:
            if not voice.get("active") or voice.get("type") == "title":
                continue
            deeper = find(voice.get("children", []) or [], voice)
            return deeper or (voice, parent)
        # titles group voices: look inside the active one
        for voice in voices:
            if voice.get("active") and voice.get("type") == "title":
                return find(voice.get("children", []) or [], None)
        return None

    found = find(_active_voices(request), None)
    if not found:
        return None
    voice, parent = found
    if voice.get("icon"):
        return str(voice["icon"])
    if parent is not None:
        return str(parent.get("icon") or DEFAULT_ICONS.get(parent.get("type", ""), "folder"))
    return DEFAULT_ICONS.get(voice.get("type", ""))


def url_icons(request: HttpRequest) -> dict[str, str]:
    """The icon of each url of the menu (without the language prefix), once per
    request: the icon of its voice, of the voice holding it, or the default of
    its type."""
    cached: dict[str, str] | None = getattr(request, "_baton_url_icons", None)
    if cached is not None:
        return cached
    icons: dict[str, str] = {}

    def walk(voices: list[Voice], inherited: str | None) -> None:
        for voice in voices:
            own = voice.get("icon") or None
            url = voice.get("url")
            if url and voice.get("type") != "title":
                fallback = DEFAULT_ICONS.get(str(voice.get("type")), "link-2")
                icons.setdefault(_path_without_language(str(url)), str(own or inherited or fallback))
            # the children of a title do not take its icon, the ones of a voice do
            walk(voice.get("children", []) or [], None if voice.get("type") == "title" else (own or inherited))

    walk(_active_voices(request), None)
    # the lists of Baton's own models, when not in the menu
    for label, icon in MODEL_ICONS.items():
        path = _changelist_path(*label.split("."))
        if path:
            icons.setdefault(path, icon)
    setattr(request, "_baton_url_icons", icons)
    return icons
