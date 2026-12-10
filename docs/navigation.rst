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

Tabs
~~~~

``DASHBOARD_TABS`` puts tabs on the dashboard: they are yours, in your order, with your labels and contents. Baton has no tab of its own and puts nothing in them; without ``DASHBOARD_TABS`` the dashboard shows the apps. Each tab is a dict:

- ``label``: the title of the tab (``gettext_lazy`` for a translated one).
- ``icon``: optional, the name of a `Lucide <https://lucide.dev/icons>`_ icon.
- ``template``: a template of your project, drawn with the context of the page (``request``, ``user``, ``app_list``) and the variables of ``context``;
- or ``"apps": True``: the apps as boxes. Without a tab of the apps they are not on the dashboard; the sidebar lists them anyway.
- ``context``: optional, the variables the tab gives its template, e.g. a link from the environment.
- ``lazy``: optional, ``True`` loads the tab when it opens, from the view ``baton-dashboard-tab`` (staff only), so the dashboard does not wait for it: for a template that asks a slow service. Its template gets the context of the request; the scripts in it do not run: put them in static files, as controllers (see :doc:`javascript`).
- ``perms``: optional, a list of permissions: the tab shows to a user who has one of them, as a voice of ``MENU``.
- ``visible``: optional, a function of the request, or its dotted path, that says whether its user sees the tab (with ``perms`` too, both must let them).

One tab alone shows without the bar of the tabs. Without ``perms`` and ``visible`` a tab shows to all the staff; a user who may see none of the tabs gets the apps, as without tabs, and a lazy tab is not loaded for a user it is not for (404). The widgets of ``baton/dashboard.html`` stay above the tabs.

.. code-block:: python

    from django.utils.translation import gettext_lazy as _

    BATON = {
        "DASHBOARD_TABS": [
            {
                "label": _("Traffic"),
                "icon": "chart-line",
                "template": "admin/dashboard/traffic.html",
                "context": {"report_url": os.getenv("TRAFFIC_REPORT_URL")},
            },
            {"label": _("Search"), "icon": "search", "template": "search/admin/semantic_search_status.html", "lazy": True,
             "perms": ["search.view_index"]},
            {"label": "AI", "icon": "sparkles", "template": "admin/dashboard/ai.html", "lazy": True,
             "visible": "dashboard.visibility.not_a_guest"},
            {"label": _("Applications"), "icon": "layout-grid", "apps": True},
        ],
    }

    # dashboard/visibility.py
    def not_a_guest(request):
        return not request.user.groups.filter(name="Guests").exists()

Something embedded in a tab (a frame, a chart) can follow the theme of the admin with the ``baton:theme`` event (see :doc:`javascript`); with a CSP, its host goes in the policy (see :doc:`csp`). ``{% baton_ai_stats %}`` (see :doc:`ai`) fits in a tab too, better a lazy one: the stats are a request to the service.

The open tab is in the address (``#traffic``, from its label), so a reload keeps it.

Deletions
---------

The confirmation lists what goes with the object, as links: the links of a many-to-many relation show the object on the other side, the objects edited inline in another page link that page.

History
-------

For the superusers only, every action of every user in the admin (Django's log), read only: when, who, what kind (added, changed, deleted), the model, the object (a link to it, unless deleted) and the details. The filters choose a user, an app, a model, a kind of action, a period; the search looks in the objects, the details and the names of the users. Each action opens on its own page. The button "History" on the list of a model and on the page of an app opens it filtered by them.

It is the model ``baton.History``, a proxy of Django's ``LogEntry``: in a custom ``MENU``, add it as ``{"type": "model", "name": "history", "app": "baton"}``. ``BATON['HISTORY'] = False`` leaves it out.
