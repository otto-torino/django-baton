Installation
============

Baton 6 needs Django 6.1 or later (and so Python 3.12 or later).

1. **Install it:**

   .. code-block:: bash

       pip install django-baton

2. **Add it to** ``INSTALLED_APPS``: ``baton`` **before** ``django.contrib.admin``, and ``baton.autodiscover`` **last**:

   .. code-block:: python

       # settings.py
       INSTALLED_APPS = [
           # ...
           "baton",  # before django.contrib.admin
           "django.contrib.admin",
           # ...
           "baton.autodiscover",  # the last one
       ]

3. **Run the migrations** (the themes of the admin, the history):

   .. code-block:: bash

       python manage.py migrate

4. **Update the URLs:** import ``admin`` from ``baton.autodiscover``, and include Baton's URLs:

   .. code-block:: python

       # urls.py
       from baton.autodiscover import admin
       from django.urls import include, path

       urlpatterns = [
           path("admin/", admin.site.urls),
           path("baton/", include("baton.urls")),
       ]

Why two entries?
----------------

``baton`` comes before ``django.contrib.admin`` because it overrides the admin's templates. ``baton.autodiscover`` comes last because it replaces the admin site with Baton's (``BatonAdminSite``, which reads ``SITE_HEADER`` and the other settings), copying the models every app has already registered with Django's site: so your apps register as usual.

Templates
---------

Baton overrides Django's admin templates (``admin/base.html``, the list, the form, the login...) and keeps their blocks. A project overriding ``admin/base_site.html`` extends Baton's one and fills only the blocks it changes:

.. code-block:: django

    {% extends "admin/base_site.html" %}
    {% load static %}
    {% block extrahead %}
      {{ block.super }}
      <script src="{% static 'myapp/admin.js' %}"></script>
    {% endblock %}

Type checking
-------------

Baton's Python code is typed and ships ``py.typed``: mypy and the other type checkers read its annotations in your project (``BatonSortableMixin``, ``BatonAiImageField``, the filters...).
