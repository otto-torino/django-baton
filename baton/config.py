# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import Any, cast

from django.conf import settings
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy as _

# the fields of the AI corrections (BATON['AI']['CORRECTION_SELECTORS']): the
# textareas and the text inputs, but not the ones whose name says they are not
# prose (names, slugs, codes, urls, emails, passwords) nor dates and times
DEFAULT_CORRECTION_SELECTORS = [
    "textarea",
    "input[type=text]:not(.vDateField):not(.vTimeField):not([name*=name]):not([name*=slug]):not([name*=code]):not([name*=url]):not([name*=email]):not([name*=password]):not([name*=subject_location])",
]

default_config: dict[str, Any] = {
    "SITE_TITLE": "Baton",
    # baton-logo-light shows in the light theme (the dark logo), baton-logo-dark in the dark one
    "SITE_HEADER": '<img class="baton-logo-light" src="%sbaton/img/logo_dark.png" alt="Baton">'
    '<img class="baton-logo-dark" src="%sbaton/img/logo.png" alt="Baton">'
    % (settings.STATIC_URL, settings.STATIC_URL),
    "INDEX_TITLE": _("Site administration"),
    "SUPPORT_HREF": "https://github.com/otto-torino/django-baton/issues",
    "COPYRIGHT": 'copyright © 2022 <a href="https://www.otto.to.it">Otto srl</a>',  # noqa
    "POWERED_BY": '<a href="https://www.otto.to.it">Otto srl</a>',
    "IMAGE_PREVIEW_WIDTH": 200,
    "CONFIRM_UNSAVED_CHANGES": True,
    "SHOW_MULTIPART_UPLOADING": True,
    "ENABLE_IMAGES_PREVIEW": True,
    "CHANGEFORM_FIXED_SUBMIT_ROW": True,
    "GROUP_TRANSLATED_FIELDS": True,
    # a select with more options than this becomes a field with a search; 0 keeps them all native
    "SELECT_SEARCH_THRESHOLD": 20,
    "MENU_ALWAYS_COLLAPSED": False,
    "MENU_SECTIONS_ALWAYS_OPEN": False,
    "MESSAGES_TOASTS": False,
    "LOGIN_SPLASH": None,
    "SEARCH_FIELD": None,
    "FORCE_THEME": None,
    # the history of every action in the admin (Django's LogEntry), for the superusers
    "HISTORY": True,
    # the theme of the admin (baton/theme.py): PRIMARY, ACCENT, RADIUS, DENSITY, FONT, CSS
    "THEME": None,
    "BATON_CLIENT_ID": None,
    "BATON_CLIENT_SECRET": None,
    "AI": None,
    # the tabs of the dashboard (baton/dashboard.py): a list of
    # {"label", "icon", "template" or "apps": True, "lazy", "context"}
    "DASHBOARD_TABS": None,
}


def get_config(key: str) -> Any:
    safe = [
        "SITE_HEADER",
        "COPYRIGHT",
        "POWERED_BY",
    ]
    user_settings = getattr(settings, "BATON", None)

    if user_settings is None:
        value = default_config.get(key, None)
    else:
        value = user_settings.get(key, default_config.get(key, None))

    if key in safe:
        # keys in `safe` always resolve to string values (see default_config)
        return mark_safe(cast(str, value))

    return value
