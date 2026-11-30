"""The strings Baton's JS builds itself, translated by Django.

They reach the page as json_script#baton-i18n (see admin/base.html), so the
translations of the JS live in the same .po files as the templates'.
"""
from __future__ import annotations

from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _

CATALOG: dict[str, str | Promise] = {
    "close": _("Close"),
    "cancel": _("Cancel"),
    "confirm": _("Confirm"),
    "loading": _("Loading…"),
    "error": _("Something went wrong"),
    "themeLight": _("Light"),
    "themeDark": _("Dark"),
    "themeSystem": _("System"),
    "theme": _("Theme"),
    "notifications": _("Notifications"),
    "collapseSidebar": _("Collapse sidebar"),
    "expandSidebar": _("Expand sidebar"),
    "countWord": _("word"),
    "countWords": _("words"),
    "countCharacter": _("character"),
    "countCharacters": _("characters"),
    "uploading": _("Uploading…"),
    "pinned": _("Pinned"),
    "recent": _("Recent"),
    "pin": _("Pin to the sidebar"),
    "unpin": _("Unpin"),
    "palettePages": _("Pages"),
    "paletteAdd": _("Add"),
    "paletteRecent": _("Recently changed"),
    "paletteCommands": _("Commands"),
    "paletteResults": _("Search results"),
    "paletteSearching": _("Searching…"),
    "paletteNoResults": _("No results for “%(query)s”"),
    "paletteThemeLight": _("Use the light theme"),
    "paletteThemeDark": _("Use the dark theme"),
    "paletteThemeSystem": _("Use the theme of the system"),
    "paletteViewSite": _("View site"),
    "paletteChangePassword": _("Change password"),
    "paletteLogOut": _("Log out"),
    "inlineMove": _("Drag to reorder; use arrow keys to move"),
    "inlineEdit": _("Open or close the form"),
    "inlineActions": _("Other actions"),
    "inlineMoveUp": _("Move up"),
    "inlineMoveDown": _("Move down"),
    "inlineDelete": _("Delete"),
    "inlineRestore": _("Undo deletion"),
    "sortNotOrdered": _("Rows can be dragged only when the list is ordered by"),
    "sortReset": _("Order by it"),
    "sortUnsaved": _("Save the changes in the list before reordering it"),
    "sortError": _("The order could not be saved"),
}


def js_catalog() -> dict[str, str]:
    return {key: str(value) for key, value in CATALOG.items()}
