"""The strings Baton's JS builds itself, translated by Django.

They reach the page as json_script#baton-i18n (see admin/base.html), so the
translations of the JS live in the same .po files as the templates'.
"""
from __future__ import annotations

from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _
from django.utils.translation import gettext_noop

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
    "selectSearch": _("Search…"),
    "selectSearchNoResults": _("No results"),
    "selectSearchMore": _("%(count)s more: type to narrow the list"),
    "paletteThemeLight": _("Use the light theme"),
    "paletteThemeDark": _("Use the dark theme"),
    "paletteThemeSystem": _("Use the theme of the system"),
    "paletteViewSite": _("View site"),
    "paletteChangePassword": _("Change password"),
    "paletteLogOut": _("Log out"),
    "shortcutsTitle": _("Keyboard shortcuts"),
    "shortcutsEverywhere": _("Everywhere"),
    "shortcutsPalette": _("In the command palette"),
    "shortcutsForms": _("In a form"),
    "shortcutPalette": _("Open the command palette"),
    "shortcutSearch": _("Search the list, or open the palette"),
    "shortcutHelp": _("Show these shortcuts"),
    "shortcutClose": _("Close a dialog, the palette or the filters"),
    "shortcutMove": _("Move between the results"),
    "shortcutOpen": _("Open the result"),
    "shortcutSave": _("Save and continue editing"),
    "shortcutTabs": _("Move between the tabs (on a tab)"),
    "shortcutClick": _("click"),
    "shortcutSpelling": _("Check the spelling of a field (Baton AI)"),
    "inlineMove": _("Drag to reorder; use arrow keys to move"),
    "inlineEdit": _("Open or close the form"),
    "inlineActions": _("Other actions"),
    "inlineMoveUp": _("Move up"),
    "inlineMoveDown": _("Move down"),
    "inlineDelete": _("Delete"),
    "inlineRestore": _("Undo deletion"),
    # the summary of a row: a value of JSON that is a list (the points of a line on a map)
    "inlineSummaryItem": _("%(count)s element"),
    "inlineSummaryItems": _("%(count)s elements"),
    "sortNotOrdered": _("Rows can be dragged only when the list is ordered by"),
    "sortReset": _("Order by it"),
    "sortUnsaved": _("Save the changes in the list before reordering it"),
    "sortError": _("The order could not be saved"),
    "save": _("Save"),
    "back": _("Back"),
    # AI
    "aiApiError": _("There was an error while generating the AI response"),
    "aiEmptyAnswer": _("The AI returned an empty answer: the field was left as it was"),
    "translate": _("Translate"),
    "nothingToTranslate": _("There is nothing to translate: the translations are already filled in"),
    "checkSpelling": _("Check spelling (or Ctrl/Cmd + click on the field)"),
    "noCorrections": _("No corrections needed"),
    "Original": _("Original"),
    "Correction": _("Correction"),
    "Diff": _("Diff"),
    "useCorrection": _("Use correction"),
    "summarizeFrom": _("Summarize from"),
    "generateSummary": _("Summarize in"),
    "emptySummarySource": _("To generate “%(target)s”, fill in the field “%(source)s” first"),
    "words": _("Words"),
    "useBulletedList": _("Use a bulleted list"),
    "generate": _("Generate"),
    "generateAltText": _("Generate alt text"),
    "visionNoImage": _("Choose an image first"),
    "visionTargetFilled": _("“%(target)s” is already filled in: empty it to generate a new text"),
    "generateImageFromAI": _("Generate image from AI"),
    "imageGenerationError": _("There was an error generating the image"),
    "fileName": _("File name"),
    "aspectRatio": _("Aspect ratio"),
    "describeImageContent": _("Describe the image content"),
    "useImage": _("Use image"),
    "imageSubject": _("Subject of the image"),
    "suggestTags": _("Suggest tags"),
    "tagSuggestions": _("Tag suggestions"),
    "existingTags": _("Existing tags"),
    "newTagCandidates": _("New tag candidates"),
    "noTagSuggestions": _("No tag suggestions found"),
    "useSelectedTags": _("Use selected tags"),
}


def js_catalog() -> dict[str, str]:
    return {key: str(value) for key, value in CATALOG.items()}


# Strings of Django that its catalogs do not translate yet (new in Django 6.1),
# or translate with a mistake (a full stop at the end of a button): Baton's
# catalogs come first, as baton comes before django.contrib.admin in
# INSTALLED_APPS.
DJANGO_STRINGS = (
    gettext_noop("- Select an option -"),
    gettext_noop("Add another %(verbose_name)s"),
)
