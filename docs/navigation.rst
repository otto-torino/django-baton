Navigation
==========

Command palette
---------------

Ctrl+K / Cmd+K, the search field of the header, or ``/`` where the page has no search of its own. It finds the pages of the menu and of the admin, "Add ..." for the models the user can add, the objects they changed lately, the pinned pages, your ``SEARCH_FIELD`` (see :doc:`configuration`), and commands (theme, sidebar, view site, change password, keyboard shortcuts, log out). Arrows to move, Enter to go.

.. image:: screenshots/palette-light.png
   :alt: The command palette

Breadcrumbs
-----------

The breadcrumbs are in the header. Beside the model, a button switches between the models of its app; on a change form, beside the object, one switches between the objects of the model: the first 20, and a search with the ``search_fields`` of its admin.

Pinned and recent pages
-----------------------

The pin next to the title of a list or of a form keeps the page at the top of the sidebar; the last pages visited are there too. The browser keeps them, and shows them in the current language.

A page of your own (a view in the admin, with Baton's base template) takes part when its template describes it: it goes among the recent pages, and a button with ``data-baton-pin`` pins it:

.. code-block:: django

    {% load baton_tags %}
    {% block content_title %}
      <h1>{{ title }}
        <button type="button" class="b-btn b-btn-ghost b-btn-icon b-btn-sm" data-baton-pin aria-pressed="false">{% baton_icon "pin" %}</button>
      </h1>
      {# the label, a detail shown beside it #}
      {% baton_page_meta title "Reports" as page_meta %}{{ page_meta|json_script:"baton-page" }}
    {% endblock %}

Sidebar
-------

The sidebar collapses to a rail of icons on wide screens, and becomes a drawer on small ones. ``admin/base.html`` renders it with ``{% baton_menu %}``, and the switches of the breadcrumbs with ``{% baton_model_switcher %}`` and ``{% baton_object_switcher %}``: a project with a base template of its own uses the same tags.

The browser keeps the choices of each user in ``localStorage``: ``baton-pinned`` and ``baton-recent`` (the pages), ``baton-sidebar`` (collapsed or not), ``baton-sections`` (the sections of the menu open or closed), ``baton-theme`` (light, dark or auto, mirrored in ``html[data-theme-preference]``).

Language
--------

With more than one language in ``LANGUAGES`` and the view of Django that changes it in the URLs, the footer has a choice of the language:

.. code-block:: python

    # urls.py
    urlpatterns = [
        path("i18n/", include("django.conf.urls.i18n")),
        # ...
    ]

Keyboard shortcuts
------------------

``?`` (or "Keyboard shortcuts" in the palette) lists them: Ctrl+K / Cmd+K for the palette, ``/`` for the search, Ctrl+S / Cmd+S in a form, the arrows on the tabs.

Dashboard
---------

A greeting, "Add ..." for the models the user added objects to lately, where they still may, the apps as boxes with "Add" on their models, and your recent actions; a superuser sees everyone's, with who did them, and a link to the history.

Widgets of your own go above the apps: put them in a template ``baton/dashboard.html`` of your project, in an app listed before ``baton`` in ``INSTALLED_APPS`` or in a directory of ``TEMPLATES['DIRS']``. It gets the context of the index (``request``, ``user``, ``app_list``), and can use Baton's components (see :doc:`themes`):

.. code-block:: django

    {# templates/baton/dashboard.html #}
    <div class="mb-6 grid gap-3 sm:grid-cols-3">
      <div class="b-card p-4">...</div>
    </div>

The testapp has an example: the articles by status.

Analytics and AI tabs
~~~~~~~~~~~~~~~~~~~~~

Configured, two tabs take the place of the apps on the dashboard (the sidebar lists them anyway), for all the staff. One alone shows without the bar of the tabs; with none the dashboard shows the apps.

- **Analytics:** a shared dashboard of `Plausible <https://plausible.io>`_, from the link of its sharing, in the theme of the admin. The link holds a token (``auth``): keep it in the environment. A Plausible of your own works too: Baton loads ``/js/embed.host.js`` from the host of the link. ``HEIGHT`` is the height of the frame, 1600 pixels by default.
- **AI:** the use of Baton AI (``{% baton_ai_stats %}``, see :doc:`ai`), when its credentials are set, and under it the templates of your project in ``AI['DASHBOARD_TEMPLATES']``, drawn with the context of the request. The tab loads when it opens, from the view ``baton-ai-dashboard`` (staff only), so the dashboard does not wait for Baton AI. The scripts in its templates do not run: put them in static files, as controllers (see :doc:`javascript`).

.. code-block:: python

    BATON = {
        "ANALYTICS": {"PLAUSIBLE_URL": os.getenv("PLAUSIBLE_URL")},
        "AI": {
            # ...
            "DASHBOARD_TEMPLATES": ["search/admin/semantic_search_status.html"],
        },
    }

The open tab is in the address (``#analytics``, ``#ai``), so a reload keeps it.

Deletions
---------

The confirmation lists what goes with the object, as links: the links of a many-to-many relation show the object on the other side, the objects edited inline in another page link that page.

History
-------

For the superusers only, every action of every user in the admin (Django's log), read only: when, who, what kind (added, changed, deleted), the model, the object (a link to it, unless deleted) and the details. The filters choose a user, an app, a model, a kind of action, a period; the search looks in the objects, the details and the names of the users. Each action opens on its own page. The button "History" on the list of a model and on the page of an app opens it filtered by them.

It is the model ``baton.History``, a proxy of Django's ``LogEntry``: in a custom ``MENU``, add it as ``{"type": "model", "name": "history", "app": "baton"}``. ``BATON['HISTORY'] = False`` leaves it out.
