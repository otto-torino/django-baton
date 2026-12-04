Change Form
===========

The form: the fieldsets as boxes with their title and description above, the labels above the fields, the save bar at the bottom (Ctrl+S / Cmd+S saves and continues). After a failed save, the fields with an error are listed below the error note, each a link to its tab or inline row, and the first one is focused.

.. image:: screenshots/changeform-light.png
   :alt: A change form with tabs

- The versions of a field in several languages (django-modeltranslation) share a row.
- Yes / no fields are a segmented control "No | Yes", and groups of radios (``radio_fields``) a segmented control of their choices.
- A counter of words and characters under every textarea; a preview of the uploaded images; the date and time fields with their shortcuts and a calendar in Baton's style.

Form Tabs
---------

Tabs for fieldsets and inlines, from the classes of the fieldsets:

.. code-block:: python

    class NewsAdmin(admin.ModelAdmin):
        inlines = [AttachmentsInline, VideosInline]
        fieldsets = (
            ("Main", {
                "fields": ("title", "body"),
                "classes": (
                    "baton-tabs-init",                    # required, on the first fieldset
                    "baton-tab-fs-flags",                 # a tab for the fieldset with tab-fs-flags
                    "baton-tab-inline-attachments",       # a tab for an inline (its model or related name)
                    "baton-tab-group-fs-media--inline-videos",  # a tab with a fieldset and an inline
                ),
            }),
            ("Flags", {"fields": ("published",), "classes": ("tab-fs-flags",)}),
            ("Media", {"fields": ("image",), "classes": ("tab-fs-media",)}),
        )
        baton_tab_icons = {"main-tab": "file-text", "fs-flags": "flag", "inline-attachments": "paperclip"}

- ``order-N`` on the first fieldset is the position of its own tab; ``tab-fs-none`` keeps a fieldset outside the tabs; the other fieldsets join the first tab.
- ``baton_tab_icons`` gives each tab a `Lucide <https://lucide.dev/icons/>`_ icon, keyed as the tabs (``main-tab``, ``fs-NAME``, ``inline-NAME``, ``group-...``), or use a ``tab-icon-NAME`` class on a fieldset.
- A tab with errors opens first, and the hash of the URL keeps the tab (``#fs-flags``) across a "save and continue".

Form Includes
-------------

Templates of your own around the fields of the form, with ``original`` in their context:

.. code-block:: python

    class NewsAdmin(admin.ModelAdmin):
        baton_form_includes = [
            ("news/admin_title_hint.html", "title", "right"),
            ("news/admin_body_notes.html", "body", "above"),
        ]  # positions: top, bottom (in the row), above, below (around it), right (beside the field)
        baton_form_object_tools_include = ("news/admin_form_tools.html", "left")  # an <li> of the tools: left, right

Templates around the fields of a fieldset, chosen by one of its classes, and a tab made of a template: a fieldset without fields shows only its templates.

.. code-block:: python

    class NewsAdmin(admin.ModelAdmin):
        fieldsets = (
            ("Main", {"fields": ("title", "body"), "classes": ("baton-tabs-init", "baton-tab-fs-stats")}),
            ("Stats", {"fields": (), "classes": ("tab-fs-stats",)}),
        )
        baton_fieldset_includes = [
            ("news/admin_stats.html", "tab-fs-stats", "bottom"),
        ]  # positions: top (before the fields), bottom (after them)

Inlines
-------

- Each object of a stacked inline is a box of its own, with a header: its name, a summary of its fields, a toggle and a menu (delete, restore, move). Tabular inlines keep their table, with the same menu.
- ``classes = ("collapse-entry",)`` starts the existing objects collapsed, ``"expand-first"`` keeps the first one open; the new ones and the ones with errors stay open.
- An editable ``position``, ``sort_order`` or ``order`` field is hidden and the objects move by dragging, with the arrow keys or with Move up / Move down. The model orders by that field. Moving an object moves its box in the page, which reloads the iframes in it: a rich text editor that writes its field only on submit loses the text typed since the page opened. An editor that keeps its field up to date as it changes loses nothing; with the others, save before moving the objects.
