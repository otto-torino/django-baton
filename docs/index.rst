Django Baton
============

**A modern, accessible and AI-enhanced Django admin, in the style of GitHub: light and dark themes, a command palette, and a theme of your own colors.**

Django Baton replaces the look and the feel of the Django admin, keeping its URLs, its ``ModelAdmin`` options and its templates' blocks. Baton 6 is a rewrite: the pages are rendered by the server in the new design (nothing jumps while the page loads), styled with Tailwind CSS after GitHub's Primer, with Lucide icons, and a single small script.

Try the live demo at `django-baton.sqrt64.it <https://django-baton.sqrt64.it/>`_, user ``demo``, password ``demo``. The code is on `GitHub <https://github.com/otto-torino/django-baton>`_.

.. image:: screenshots/changelist-light.png
   :alt: Django Baton, a list in the light theme

What's New in Baton 6
---------------------

- **A new design**, after GitHub's: a full-width header with the breadcrumbs, a sidebar that collapses to a rail of icons, boxes with their titles above, light and dark ("dimmed") themes that follow the system.
- **Command palette** (Ctrl+K / Cmd+K): go to any page, add an object, reopen the ones you changed, switch theme.
- **Switch from the breadcrumbs** between the models of an app and between the objects of a model.
- **Pinned and recent pages** at the top of the sidebar.
- **Modern lists and forms**: filters in a drawer with removable chips, a bar for the bulk actions, a save bar that knows about unsaved changes, tabs with icons, the translations of a field side by side, segmented controls for yes / no fields and groups of radios.
- **Themes of your colors**: ``BatonTheme`` and ``BATON['THEME']`` set the primary and accent colors (for light and dark), the radius, the density and the font, with a live preview.
- **Accessible**: AA contrast in both themes, keyboard navigation, ARIA on tabs, menus and dialogs, right-to-left languages.
- **Content Security Policy** ready: no inline styles or scripts without a nonce.
- Translations in Italian, Spanish and Persian.

Baton 6 needs **Django 6.1** or later. Upgrading from Baton 5? Read the `migration guide (MIGRATION.md) <https://github.com/otto-torino/django-baton/blob/master/MIGRATION.md>`_: it lists every change a project may have to act on.

Screenshots
-----------

.. image:: screenshots/dashboard-dark.png
   :alt: The dashboard, dark theme

.. image:: screenshots/changeform-light.png
   :alt: A change form with tabs

.. image:: screenshots/palette-light.png
   :alt: The command palette

.. image:: screenshots/filters-light.png
   :alt: The filters drawer

.. image:: screenshots/theme-light.png
   :alt: A theme being edited, with its preview

.. image:: screenshots/login-light.png
   :alt: The login

Translations
------------

Baton is translated in Italian, Spanish and Persian; the strings of its JS are translated by Django too, in the same catalogs. Persian and the other right-to-left languages get a mirrored layout. A project can replace any string of Baton's JS, see :doc:`javascript`.

Contents
--------

.. toctree::
   :maxdepth: 2

   installation
   configuration
   themes
   navigation
   changelist
   changeform
   ai
   javascript
   csp
   development

API reference
-------------

.. toctree::
   :maxdepth: 2

   modules
