Django Baton
============

**A modern, accessible and AI-enhanced Django admin: light and dark themes, a command palette, and a theme of your own colors.**

Django Baton replaces the look and the feel of the Django admin, keeping its URLs, its ``ModelAdmin`` options and its templates' blocks. Baton 6 is a rewrite: the pages are rendered by the server in the new design, styled with Tailwind CSS, with Lucide icons.

.. warning::

   **Baton 6 is a beta.** ``pip install django-baton`` still installs Baton 5, the stable version. To try Baton 6, install the pre-release explicitly, on a staging copy of your project first:

   .. code-block:: bash

       pip install --pre "django-baton==6.0.0b10"

   It requires Django 6.1+ and Python 3.12+. Before upgrading, read `MIGRATION.md <https://github.com/otto-torino/django-baton/blob/6.0.0b10/MIGRATION.md>`_: it lists every change your project may have to act on.

   **Found a problem? Please** `open an issue <https://github.com/otto-torino/django-baton/issues>`_, with your Django version and the page where it happens: the stable 6.0 comes once the beta has had some use.

Try the live demo at `django-baton.sqrt64.it <https://django-baton.sqrt64.it/>`_, user ``demo``, password ``demo``. The code is on `GitHub <https://github.com/otto-torino/django-baton>`_.

.. image:: screenshots/changelist-light.png
   :alt: Django Baton, a list in the light theme

What's New in Baton 6
---------------------

- **A new design**: a full-width header with the breadcrumbs, a sidebar that collapses to a rail of icons, boxes with their titles above, light and dark themes that follow the system.
- **Command palette** (Ctrl+K / Cmd+K): go to any page, add an object, reopen the ones you changed, switch theme.
- **Switch from the breadcrumbs** between the models of an app and between the objects of a model.
- **Pinned and recent pages** at the top of the sidebar.
- **History** of every action of the admin, for the superusers, with filters by user and model.
- **Modern lists and forms**: filters in a drawer with removable chips, a bar for the bulk actions, a save bar that knows about unsaved changes, tabs with icons, the translations of a field side by side, segmented controls for yes / no fields and groups of radios.
- **Themes of your colors**: ``BatonTheme`` and ``BATON['THEME']`` set the primary and accent colors, the sidebar and the boxes (for light and dark), the radius, the density, the font and the size of the text, with a live preview.
- **Accessible**: AA contrast in both themes, keyboard navigation, ARIA on tabs, menus and dialogs, right-to-left languages.
- **Content Security Policy** ready: no inline styles or scripts without a nonce.
- Translations in Italian, Spanish and Persian.

Baton 6 needs **Django 6.1** or later. Upgrading from Baton 4 or 5? Read the `migration guide (MIGRATION.md) <https://github.com/otto-torino/django-baton/blob/6.0.0b10/MIGRATION.md>`_: it lists every change a project may have to act on.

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

.. image:: screenshots/theme.png
   :alt: A theme being edited, with its preview, light and dark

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
