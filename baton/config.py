# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import Any, cast

from django.conf import settings
from django.utils.safestring import mark_safe
from django.utils.translation import gettext as _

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
    "MENU_TITLE": _("Menu"),
    "SUPPORT_HREF": "https://github.com/otto-torino/django-baton/issues",
    "COPYRIGHT": 'copyright © 2022 <a href="https://www.otto.to.it">Otto srl</a>',  # noqa
    "POWERED_BY": '<a href="https://www.otto.to.it">Otto srl</a>',
    "IMAGE_PREVIEW_WIDTH": 200,
    "CONFIRM_UNSAVED_CHANGES": True,
    "SHOW_MULTIPART_UPLOADING": True,
    "ENABLE_IMAGES_PREVIEW": True,
    "COLLAPSABLE_USER_AREA": False,
    "CHANGELIST_FILTERS_IN_MODAL": True,
    "CHANGELIST_FILTERS_ALWAYS_OPEN": False,
    "CHANGELIST_FILTERS_FORM": False,
    "CHANGEFORM_FIXED_SUBMIT_ROW": True,
    "GROUP_TRANSLATED_FIELDS": True,
    "MENU_ALWAYS_COLLAPSED": False,
    "MENU_SECTIONS_ALWAYS_OPEN": False,
    "MESSAGES_TOASTS": False,
    "GRAVATAR_DEFAULT_IMG": "retro",
    "GRAVATAR_ENABLED": True,
    "LOGIN_SPLASH": None,
    "SEARCH_FIELD": None,
    "FORCE_THEME": None,
    # the avatar of the staff: a callable (or its dotted path) user -> url or
    # None, for a project with its own; else the one uploaded in My profile
    "AVATAR": None,
    # the theme of the admin (baton/theme.py): PRIMARY, ACCENT, RADIUS, DENSITY, FONT, CSS
    "THEME": None,
    "BATON_CLIENT_ID": None,
    "BATON_CLIENT_SECRET": None,
    "AI": None,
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
