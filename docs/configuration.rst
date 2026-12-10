Configuration
=============

Settings
--------

Baton reads the ``BATON`` dictionary of the settings. Every key is optional.

.. code-block:: python

    # settings.py
    BATON = {
        "SITE_HEADER": '<img class="baton-logo-light" src="/static/img/logo-dark.svg" alt="ACME">'
                       '<img class="baton-logo-dark" src="/static/img/logo-light.svg" alt="ACME">',
        "SITE_TITLE": "ACME",
        "INDEX_TITLE": "Administration",
        "SUPPORT_HREF": "https://github.com/acme/site/issues",
        "COPYRIGHT": 'copyright © 2026 <a href="https://acme.example">ACME</a>',
        "POWERED_BY": '<a href="https://acme.example">ACME</a>',
        "CONFIRM_UNSAVED_CHANGES": True,
        "SHOW_MULTIPART_UPLOADING": True,
        "ENABLE_IMAGES_PREVIEW": True,
        "IMAGE_PREVIEW_WIDTH": 200,
        "CHANGEFORM_FIXED_SUBMIT_ROW": True,
        "GROUP_TRANSLATED_FIELDS": True,
        "SELECT_SEARCH_THRESHOLD": 20,
        "MENU_ALWAYS_COLLAPSED": False,
        "MENU_SECTIONS_ALWAYS_OPEN": False,
        "MESSAGES_TOASTS": ["error"],
        "LOGIN_SPLASH": "/static/img/login-splash.jpg",
        "FORCE_THEME": None,
        "HISTORY": True,
        "THEME": {"ACCENT": "#8250df", "RADIUS": "large"},
        "SEARCH_FIELD": {"label": "Search contents", "url": "/admin/search/"},
        "MENU": (...),  # see Menu
        # Baton AI
        "BATON_CLIENT_ID": os.getenv("BATON_CLIENT_ID"),
        "BATON_CLIENT_SECRET": os.getenv("BATON_CLIENT_SECRET"),
        "AI": {...},  # see Baton AI
        # the tabs of the dashboard
        "DASHBOARD_TABS": [...],  # see Navigation
    }

.. list-table::
   :header-rows: 1
   :widths: 25 15 60

   * - Key
     - Default
     - What it does
   * - ``SITE_HEADER``
     - Baton's logo
     - The brand in the header and on the login (HTML). An image with class ``baton-logo-light`` shows in the light theme, one with ``baton-logo-dark`` in the dark one: give the light theme a dark logo, and the images an ``alt``.
   * - ``SITE_TITLE``
     - ``"Baton"``
     - The title of the pages and of the login.
   * - ``INDEX_TITLE``
     - ``"Site administration"``
     - Shown above the greeting of the dashboard.
   * - ``SUPPORT_HREF``
     - Baton's issues
     - The "Support" link of the footer.
   * - ``COPYRIGHT``, ``POWERED_BY``
     - Otto srl
     - The footer (HTML).
   * - ``CONFIRM_UNSAVED_CHANGES``
     - ``True``
     - The save bar marks unsaved changes, and leaving the page asks first. It compares the values of the fields, so a widget that writes its field only on save is not seen.
   * - ``SHOW_MULTIPART_UPLOADING``
     - ``True``
     - An overlay while a form uploads files.
   * - ``ENABLE_IMAGES_PREVIEW``
     - ``True``
     - A preview of the uploaded images in the forms.
   * - ``IMAGE_PREVIEW_WIDTH``
     - ``200``
     - Its width, in pixels.
   * - ``CHANGEFORM_FIXED_SUBMIT_ROW``
     - ``True``
     - The save bar stays at the bottom of the window.
   * - ``GROUP_TRANSLATED_FIELDS``
     - ``True``
     - The versions of a field in several languages (django-modeltranslation) share a row: side by side, the form taking the width there is, or one under the other when a column would be too narrow.
   * - ``SELECT_SEARCH_THRESHOLD``
     - ``20``
     - A select with more options than this opens a list with a search (the panel of the switches of the breadcrumbs), inside the window (not the multiple ones, nor Django's ``autocomplete_fields``). A select keeps its native look with ``data-baton-native-select`` among the ``attrs`` of its widget; ``0`` keeps them all.
   * - ``MENU_ALWAYS_COLLAPSED``
     - ``False``
     - The sidebar starts as a rail of icons, until the user chooses.
   * - ``MENU_SECTIONS_ALWAYS_OPEN``
     - ``False``
     - The sections of the sidebar are plain headings, always open.
   * - ``MESSAGES_TOASTS``
     - ``False``
     - The admin messages as toasts: ``True`` for all, or their levels (``["warning", "error"]``).
   * - ``LOGIN_SPLASH``
     - ``None``
     - An image filling the left half of the login on wide screens.
   * - ``FORCE_THEME``
     - ``None``
     - ``"light"`` or ``"dark"``: no choice of the theme for the users.
   * - ``HISTORY``
     - ``True``
     - The history of every action in the admin, by every user (Django's log), for the superusers, see :doc:`navigation`. ``False``: no such page.
   * - ``THEME``
     - ``None``
     - The theme of the admin, see :doc:`themes`.
   * - ``SEARCH_FIELD``
     - ``None``
     - A search of your own in the command palette, see `Search Field`_.
   * - ``MENU``
     - the apps
     - The sidebar, see Menu_.
   * - ``BATON_CLIENT_ID``, ``BATON_CLIENT_SECRET``, ``AI``
     - ``None``
     - Baton AI, see :doc:`ai`.
   * - ``BATON_AI_API_BASE_PATH``
     - ``https://baton.sqrt64.it/api/v1``
     - The address of the Baton AI service, for a service of your own. Read when Django starts.
   * - ``DASHBOARD_TABS``
     - ``None``
     - The tabs of the dashboard, yours: a list of ``{"label", "icon", "template"`` or ``"apps": True, "lazy", "context", "perms", "visible"}``. See :doc:`navigation`.

Menu
----

Without ``MENU``, the sidebar lists the apps and their models. ``MENU`` makes it your own: a tuple of voices.

.. code-block:: python

    from django.utils.translation import gettext_lazy as _

    "MENU": (
        {
            "type": "title",
            "label": _("System"),
            "apps": ("auth",),
            "icon": "settings",
            "default_open": True,
            "children": [
                # no label: the name of the model, translated by Django
                {"type": "model", "name": "user", "app": "auth", "icon": "user"},
                {"type": "model", "name": "group", "app": "auth", "icon": "users"},
            ],
        },
        {"type": "title", "label": _("Content"), "apps": ("news",)},
        {"type": "model", "name": "news", "app": "news", "icon": "newspaper"},
        {
            "type": "app",
            "name": "shop",
            "icon": "shopping-cart",
            "models": ({"name": "product", "icon": "package"}, {"name": "order", "icon": "receipt"}),
        },
        {
            "type": "free",
            "label": _("Reports"),
            "url": "/admin/reports/",
            "re": r"^/admin/reports/",
            "perms": ("shop.view_order",),
            "icon": "chart-column",
        },
    )

.. list-table::
   :header-rows: 1
   :widths: 15 85

   * - Type
     - Keys
   * - ``title``
     - ``label``; ``apps`` and ``perms`` (shown only to who may see them); ``children`` (its own voices, else it heads the voices that follow it); ``default_open``; ``icon``
   * - ``app``
     - ``name`` (the app label); ``label`` (default: the name of the app); ``models`` (default: all of them); ``default_open``; ``icon``
   * - ``model``
     - ``name`` and ``app``; ``label`` (default: the plural name of the model); ``icon``
   * - ``free``
     - ``label``, ``url``; ``perms``; ``re`` (a regex of the paths where it is the current voice); ``children``, ``default_open``; ``icon``

- The icons are `Lucide <https://lucide.dev/icons/>`_ names. A voice without one gets the icon of its type; the Material Symbols names of Baton 5 menus and the Font Awesome classes of Baton 4 menus (``fa fa-user``) are mapped where possible.
- Use ``gettext_lazy`` for the labels, or leave them out for apps and models: their names come translated by Django.
- The menu is built by the server (``baton.menu.MenuBuilder``), only with what the user may see, and marks the current voice.
- Every titled section opens and closes, and the browser remembers it; the section of the current page is open. ``MENU_SECTIONS_ALWAYS_OPEN`` keeps them open.
- On wide screens the sidebar collapses to a rail of icons (the button at its bottom): a titled section is the icon of its title (``icon``, else a folder), and its voices open in a panel beside it; so do the pinned and recent pages. The voices before the first title keep an icon each, and those with children open in a panel too.
- In the expanded sidebar a title with an ``icon`` shows it and its voices show none; a title without one shows none and its voices keep theirs. The children of a voice show no icon there.

Search Field
------------

``SEARCH_FIELD`` adds a search of your own to the command palette: while the user types, its results show under "Search results".

.. code-block:: python

    "SEARCH_FIELD": {"label": "Search contents", "url": "/admin/search/"},

The view receives the text as ``?text=`` and answers with JSON:

.. code-block:: python

    from django.contrib.admin.views.decorators import staff_member_required
    from django.http import JsonResponse


    @staff_member_required
    def admin_search(request):
        text = request.GET.get("text", "")
        news = News.objects.filter(title__icontains=text)[:10] if text else []
        data = [{"label": str(item), "url": f"/admin/news/news/{item.pk}/change/"} for item in news]
        return JsonResponse({"length": len(data), "data": data})
