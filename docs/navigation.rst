Navigation
==========

Command palette
---------------

Ctrl+K / Cmd+K, the search field of the header, or ``/`` where the page has no search of its own. It finds the pages of the menu and of the admin, "Add ..." for the models the user can add, the objects they changed lately, the pinned pages, your ``SEARCH_FIELD`` (see :doc:`configuration`), and commands (theme, sidebar, view site, change password, log out). Arrows to move, Enter to go.

.. image:: screenshots/palette-light.png
   :alt: The command palette

Breadcrumbs
-----------

The breadcrumbs are in the header. Beside the model, a button switches between the models of its app; on a change form, beside the object, one switches between the objects of the model: the first 20, and a search with the ``search_fields`` of its admin.

Pinned and recent pages
-----------------------

The pin next to the title of a list or of a form keeps the page at the top of the sidebar; the last pages visited are there too. The browser keeps them, and shows them in the current language.

Sidebar
-------

The sidebar collapses to a rail of icons on wide screens, and becomes a drawer on small ones.

Dashboard
---------

A greeting, the apps as boxes with "Add" on their models, and your recent actions; a superuser sees everyone's, with who did them, and a link to the history.

Deletions
---------

The confirmation lists what goes with the object, as links: the links of a many-to-many relation show the object on the other side, the objects edited inline in another page link that page.

History
-------

For the superusers only, every action of every user in the admin (Django's log), read only: when, who, what kind (added, changed, deleted), the model, the object (a link to it, unless deleted) and the details. The filters choose a user, an app, a model, a kind of action, a period; the search looks in the objects, the details and the names of the users. Each action opens on its own page. The button "History" on the list of a model and on the page of an app opens it filtered by them.

It is the model ``baton.History``, a proxy of Django's ``LogEntry``: in a custom ``MENU``, add it as ``{"type": "model", "name": "history", "app": "baton"}``. ``BATON['HISTORY'] = False`` leaves it out.
