Themes
======

Baton has a light and a dark theme; the user picks light, dark or the one of the system from their menu (unless ``FORCE_THEME``). A theme gives the admin your colors:

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Value
     - What it sets
   * - Primary color (and its dark version)
     - The main buttons (Save, Add).
   * - Accent color (and its dark version)
     - Links, focus, selection, the current voice.
   * - Sidebar color (and its dark version)
     - The background of the sidebar; its text, borders, hover and current voice follow.
   * - Surface color (and its dark version)
     - The background of the boxes (fieldsets, lists, cards); their headers follow.
   * - Corner radius
     - ``none``, ``small``, ``medium`` (the default) or ``large``.
   * - Density
     - ``comfortable`` or ``compact`` (lower fields, buttons and rows).
   * - Font
     - A font family list (the project loads the font).
   * - Text size
     - ``small``, ``medium`` (the default), ``large`` or ``x-large``: the whole admin grows or shrinks with it (15, 16, 17 or 18px with the browser's default).
   * - Extra CSS
     - Anything else, with the ``--baton-*`` variables below.

Baton derives the shades of the colors (hover, subtle backgrounds, lighter links on a dark background), so one color works in both themes; the dark versions, when given, replace them in the dark theme. The sidebar takes light text on a dark color and dark text on a light one; without its dark version, the dark theme has the same color darkened. So do the boxes: give them a light color, their headers follow it a step darker (a step lighter in the dark theme).

In the admin
------------

*Baton → Admin themes* (``BatonTheme``). The active one applies to every page. Its change form shows the whole page in the theme being edited, and previews every value, the extra CSS too, while it changes.

.. image:: screenshots/theme.png
   :alt: A theme being edited, light and dark

In the settings
---------------

``BATON["THEME"]``, with the keys ``PRIMARY``, ``ACCENT``, ``PRIMARY_DARK``, ``ACCENT_DARK``, ``SIDEBAR``, ``SIDEBAR_DARK``, ``SURFACE``, ``SURFACE_DARK``, ``RADIUS``, ``DENSITY``, ``FONT``, ``FONT_SIZE`` and ``CSS``. An active ``BatonTheme`` replaces each value it has. Invalid colors and fonts are ignored.

.. code-block:: python

    "THEME": {
        "PRIMARY": "#0f766e",
        "ACCENT": "#0e7490",
        "SIDEBAR": "#0b3a46",
        "RADIUS": "large",
        "CSS": ":root { --baton-header-bg: #e3f1f5; }",
    },

CSS variables
-------------

The extra CSS (or a stylesheet of the project) redefines these variables, under ``:root`` for the light theme and ``:root[data-theme='dark']`` for the dark one:

.. list-table::
   :header-rows: 1
   :widths: 55 45

   * - Variables
     - What they set
   * - ``--baton-canvas``, ``--baton-surface``, ``--baton-muted``, ``--baton-inset``
     - the backgrounds of the page and of the boxes
   * - ``--baton-overlay``
     - popovers, dialogs, the palette
   * - ``--baton-header-bg``, ``--baton-underline``
     - the header, the line under the current tab
   * - ``--baton-fg``, ``--baton-fg-muted``, ``--baton-fg-subtle``
     - text
   * - ``--baton-border``, ``--baton-border-muted``, ``--baton-border-strong``, ``--baton-control-border``
     - borders, the box of checkboxes
   * - ``--baton-btn-bg``, ``--baton-btn-hover``, ``--baton-btn-border``
     - buttons
   * - ``--baton-hover``, ``--baton-selected``, ``--baton-counter-bg``
     - hover, selection, counters
   * - ``--baton-sidebar-bg``, ``--baton-sidebar-fg``, ``--baton-sidebar-fg-muted``, ``--baton-sidebar-border``, ``--baton-sidebar-hover``, ``--baton-sidebar-active-bg``, ``--baton-sidebar-active-fg``, ``--baton-sidebar-overlay``
     - the sidebar: its own colors, which replace the ones of the page inside it (the sidebar color of the theme sets them all)
   * - ``--baton-success``, ``--baton-warning``, ``--baton-danger``, ``--baton-info``
     - status colors
   * - ``--baton-radius``, ``--baton-font-sans``, ``--baton-font-mono``, ``--baton-font-size``
     - the radius scale, the fonts, the size of the text (of the root: everything in rem follows)

The full list, with Baton's values, is in `theme.css <https://github.com/otto-torino/django-baton/blob/master/baton/static/baton/app/src/styles/theme.css>`_.

Components
----------

Templates of your own (includes, custom pages) can use Baton's components: ``b-btn``, ``b-btn-primary``, ``b-btn-danger``, ``b-input``, ``b-select``, ``b-card``, ``b-badge``, ``b-tag``, ``b-kbd``, and the icons with ``{% load baton_tags %}{% baton_icon "name" "classes" %}``.
