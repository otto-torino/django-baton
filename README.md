# Django Baton

[![PyPI version](https://img.shields.io/pypi/v/django-baton.svg?label=version&color=blue)](https://pypi.org/project/django-baton/)
[![Tests](https://github.com/otto-torino/django-baton/actions/workflows/tests.yml/badge.svg)](https://github.com/otto-torino/django-baton/actions/workflows/tests.yml)
[![Documentation Status](https://readthedocs.org/projects/django-baton/badge/?version=latest)](https://django-baton.readthedocs.io/en/latest/?badge=latest)
[![License](https://img.shields.io/pypi/l/django-baton)](https://github.com/otto-torino/django-baton/blob/master/LICENSE.txt)
[![Downloads](https://pepy.tech/badge/django-baton)](https://pepy.tech/project/django-baton)

**A modern, accessible and AI-enhanced Django admin: light and dark themes, a command palette, and a theme of your own colors.**

[**📖 Documentation**](https://django-baton.readthedocs.io/) &nbsp;&nbsp;|&nbsp;&nbsp; [**🚀 Live Demo**](https://django-baton.sqrt64.it/) &nbsp;&nbsp;|&nbsp;&nbsp; [Report Bug](https://github.com/otto-torino/django-baton/issues) &nbsp;&nbsp;|&nbsp;&nbsp; [Request Feature](https://github.com/otto-torino/django-baton/discussions)

---

Django Baton replaces the look and the feel of the Django admin, keeping its URLs, its `ModelAdmin` options and its templates' blocks. Baton 6 is a rewrite: the pages are rendered by the server in the new design, styled with Tailwind CSS, with Lucide icons.

> ⚠️ **Baton 6 is a beta.** `pip install django-baton` still installs Baton 5, the stable version. To try Baton 6, install the pre-release explicitly, on a staging copy of your project first:
>
> ```bash
> pip install --pre "django-baton==6.0.0b10"
> ```
>
> It requires Django 6.1+ and Python 3.12+. Before upgrading, read [MIGRATION.md](https://github.com/otto-torino/django-baton/blob/6.0.0b10/MIGRATION.md): it lists every change your project may have to act on.
>
> **Found a problem? Please [open an issue](https://github.com/otto-torino/django-baton/issues)**, with your Django version and the page where it happens: the stable 6.0 comes once the beta has had some use.

✨ **Try the Live Demo** at [**django-baton.sqrt64.it**](https://django-baton.sqrt64.it/), user `demo`, password `demo`.

![Django Baton, a list in the light theme](docs/screenshots/changelist-light.png)

## 📣 What's New in Baton 6

* **A new design**: a full-width header with the breadcrumbs, a sidebar that collapses to a rail of icons, boxes with their titles above, light and dark themes that follow the system.
* **Command palette** (Ctrl+K / Cmd+K): go to any page, add an object, reopen the ones you changed, switch theme.
* **Switch from the breadcrumbs** between the models of an app and between the objects of a model.
* **Pinned and recent pages** at the top of the sidebar.
* **History** of every action of the admin, for the superusers, with filters by user and model.
* **Modern lists and forms**: filters in a drawer with removable chips, a bar for the bulk actions, a save bar that knows about unsaved changes, tabs with icons, the translations of a field side by side, segmented controls for yes / no fields and groups of radios.
* **Themes of your colors**: `BatonTheme` and `BATON['THEME']` set the primary and accent colors, the sidebar and the boxes (for light and dark), the radius, the density, the font and the size of the text, with a live preview.
* **Accessible**: AA contrast in both themes, keyboard navigation, ARIA on tabs, menus and dialogs, right-to-left languages.
* **Content Security Policy** ready: no inline styles or scripts without a nonce.
* Translations in Italian, Spanish and Persian.

Baton 6 needs **Django 6.1** or later. Upgrading from Baton 4 or 5? Read [MIGRATION.md](MIGRATION.md). What changed in each release: [CHANGELOG.md](CHANGELOG.md).

## 📋 Table of Contents

* [Screenshots](#screenshots)
* [Installation](#installation)
* [Configuration](#configuration)
  * [Settings](#settings)
  * [Menu](#menu)
  * [Search Field](#search-field)
* [Themes](#themes)
* [Navigation](#navigation)
* [Changelist](#changelist)
  * [List Filters](#list-filters)
  * [Columns and Page Size](#columns-and-page-size)
  * [Changelist Includes](#changelist-includes)
  * [Changelist Row Attributes](#changelist-row-attributes)
  * [Sortable Changelist](#sortable-changelist)
* [Change Form](#change-form)
  * [Form Tabs](#form-tabs)
  * [Form Includes](#form-includes)
  * [Inlines](#inlines)
* [Baton AI](#baton-ai)
* [JavaScript](#javascript)
* [Translations](#translations)
* [Content Security Policy](#content-security-policy)
* [Tests](#tests)
* [Development](#development)
* [Contributing](#contributing)

## <a name="screenshots">🖼️ Screenshots</a>

| | |
|---|---|
| ![The dashboard, dark theme](docs/screenshots/dashboard-dark.png) | ![A change form with tabs](docs/screenshots/changeform-light.png) |
| ![The command palette](docs/screenshots/palette-light.png) | ![The filters drawer](docs/screenshots/filters-light.png) |
| ![A theme being edited, with its preview, light and dark](docs/screenshots/theme.png) | ![The login](docs/screenshots/login-light.png) |

## <a name="installation">🛠️ Installation</a>

Baton 6 needs Django 6.1 or later (and so Python 3.12 or later).

1. **Install it:**

    ```bash
    pip install django-baton
    ```

2. **Add it to `INSTALLED_APPS`:** `baton` **before** `django.contrib.admin`, and `baton.autodiscover` **last**:

    ```python
    # settings.py
    INSTALLED_APPS = [
        # ...
        "baton",  # before django.contrib.admin
        "django.contrib.admin",
        # ...
        "baton.autodiscover",  # the last one
    ]
    ```

3. **Run the migrations** (the themes of the admin, the history):

    ```bash
    python manage.py migrate
    ```

4. **Update the URLs:** import `admin` from `baton.autodiscover`, and include Baton's URLs:

    ```python
    # urls.py
    from baton.autodiscover import admin
    from django.urls import include, path

    urlpatterns = [
        path("admin/", admin.site.urls),
        path("baton/", include("baton.urls")),
    ]
    ```

**Why two entries?** `baton` comes before `django.contrib.admin` because it overrides the admin's templates. `baton.autodiscover` comes last because it replaces the admin site with Baton's (`BatonAdminSite`, which reads `SITE_HEADER` and the other settings), copying the models every app has already registered with Django's site: so your apps register as usual.

**Typed:** Baton's Python code ships `py.typed`, so mypy and the other type checkers read its annotations in your project.

Baton overrides Django's admin templates (`admin/base.html`, the list, the form, the login…) and keeps their blocks. A project overriding `admin/base_site.html` extends Baton's one and fills only the blocks it changes:

```django
{% extends "admin/base_site.html" %}
{% block extrahead %}
  {{ block.super }}
  <script src="{% static 'myapp/admin.js' %}"></script>
{% endblock %}
```

## <a name="configuration">⚙️ Configuration</a>

### <a name="settings">Settings</a>

Baton reads the `BATON` dictionary of the settings. Every key is optional.

```python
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
}
```

| Key | Default | What it does |
|---|---|---|
| `SITE_HEADER` | Baton's logo | The brand in the header and on the login (HTML). An image with class `baton-logo-light` shows in the light theme, one with `baton-logo-dark` in the dark one: give the light theme a dark logo, and the images an `alt`. |
| `SITE_TITLE` | `"Baton"` | The title of the pages and of the login. |
| `INDEX_TITLE` | `"Site administration"` | Shown above the greeting of the dashboard. |
| `SUPPORT_HREF` | Baton's issues | The "Support" link of the footer. |
| `COPYRIGHT`, `POWERED_BY` | Otto srl | The footer (HTML). |
| `CONFIRM_UNSAVED_CHANGES` | `True` | The save bar marks unsaved changes, and leaving the page asks first. It compares the values of the fields, so a widget that writes its field only on save is not seen. |
| `SHOW_MULTIPART_UPLOADING` | `True` | An overlay while a form uploads files. |
| `ENABLE_IMAGES_PREVIEW` | `True` | A preview of the uploaded images in the forms. |
| `IMAGE_PREVIEW_WIDTH` | `200` | Its width, in pixels. |
| `CHANGEFORM_FIXED_SUBMIT_ROW` | `True` | The save bar stays at the bottom of the window. |
| `GROUP_TRANSLATED_FIELDS` | `True` | The versions of a field in several languages (django-modeltranslation) share a row: side by side, the form taking the width there is, or one under the other when a column would be too narrow. |
| `SELECT_SEARCH_THRESHOLD` | `20` | A select with more options than this opens a list with a search (the panel of the switches of the breadcrumbs), inside the window (not the multiple ones, nor Django's `autocomplete_fields`). A select keeps its native look with `data-baton-native-select` among the `attrs` of its widget; `0` keeps them all. |
| `MENU_ALWAYS_COLLAPSED` | `False` | The sidebar starts as a rail of icons, until the user chooses. |
| `MENU_SECTIONS_ALWAYS_OPEN` | `False` | The sections of the sidebar are plain headings, always open. |
| `MESSAGES_TOASTS` | `False` | The admin messages as toasts: `True` for all, or their levels (`["warning", "error"]`). |
| `LOGIN_SPLASH` | `None` | An image filling the left half of the login on wide screens. |
| `FORCE_THEME` | `None` | `"light"` or `"dark"`: no choice of the theme for the users. |
| `HISTORY` | `True` | The history of every action in the admin, by every user (Django's log), for the superusers: a page of Baton ("History") with filters by user, model, action and date, and everyone's recent actions on the dashboard. `False`: no such page. |
| `THEME` | `None` | The theme of the admin, see [Themes](#themes). |
| `SEARCH_FIELD` | `None` | A search of your own in the command palette, see [Search Field](#search-field). |
| `MENU` | the apps | The sidebar, see [Menu](#menu). |
| `BATON_CLIENT_ID`, `BATON_CLIENT_SECRET`, `AI` | `None` | Baton AI, see [Baton AI](#baton-ai). |
| `BATON_AI_API_BASE_PATH` | `https://baton.sqrt64.it/api/v1` | The address of the Baton AI service, for a service of your own. Read when Django starts. |
| `DASHBOARD_TABS` | `None` | The tabs of the dashboard, yours: a list of `{"label", "icon", "template"` or `"apps": True, "lazy", "context", "perms", "visible"}`, see the Dashboard in [Navigation](#navigation). |

### <a name="menu">Menu</a>

Without `MENU`, the sidebar lists the apps and their models. `MENU` makes it your own: a tuple of voices.

```python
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
```

| Type | Keys |
|---|---|
| `title` | `label`; `apps` and `perms` (shown only to who may see them); `children` (its own voices, else it heads the voices that follow it); `default_open`; `icon` |
| `app` | `name` (the app label); `label` (default: the name of the app); `models` (default: all of them); `default_open`; `icon` |
| `model` | `name` and `app`; `label` (default: the plural name of the model); `icon` |
| `free` | `label`, `url`; `perms`; `re` (a regex of the paths where it is the current voice); `children`, `default_open`; `icon` |

* The icons are [Lucide](https://lucide.dev/icons/) names. A voice without one gets the icon of its type; the Material Symbols names of Baton 5 menus and the Font Awesome classes of Baton 4 menus (`fa fa-user`) are mapped where possible.
* Use `gettext_lazy` for the labels, or leave them out for apps and models: their names come translated by Django.
* The menu is built by the server (`baton.menu.MenuBuilder`), only with what the user may see, and marks the current voice.
* Every titled section opens and closes, and the browser remembers it; the section of the current page is open. `MENU_SECTIONS_ALWAYS_OPEN` keeps them open.
* On wide screens the sidebar collapses to a rail of icons (the button at its bottom): a titled section is the icon of its title (`icon`, else a folder), and its voices open in a panel beside it; so do the pinned and recent pages. The voices before the first title keep an icon each, and those with children open in a panel too.
* In the expanded sidebar a title with an `icon` shows it and its voices show none; a title without one shows none and its voices keep theirs. The children of a voice show no icon there.

### <a name="search-field">Search Field</a>

`SEARCH_FIELD` adds a search of your own to the command palette: while the user types, its results show under "Search results".

```python
"SEARCH_FIELD": {"label": "Search contents", "url": "/admin/search/"},
```

The view receives the text as `?text=` and answers with JSON:

```python
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse


@staff_member_required
def admin_search(request):
    text = request.GET.get("text", "")
    news = News.objects.filter(title__icontains=text)[:10] if text else []
    data = [{"label": str(item), "url": f"/admin/news/news/{item.pk}/change/"} for item in news]
    return JsonResponse({"length": len(data), "data": data})
```

## <a name="themes">🎨 Themes</a>

Baton has a light and a dark theme; the user picks light, dark or the one of the system from their menu (unless `FORCE_THEME`). A theme gives the admin your colors:

| Value | What it sets |
|---|---|
| Primary color (and its dark version) | The main buttons (Save, Add). |
| Accent color (and its dark version) | Links, focus, selection, the current voice. |
| Sidebar color (and its dark version) | The background of the sidebar; its text, borders, hover and current voice follow. |
| Surface color (and its dark version) | The background of the boxes (fieldsets, lists, cards); their headers follow. |
| Corner radius | `none`, `small`, `medium` (the default) or `large`. |
| Density | `comfortable` or `compact` (lower fields, buttons and rows). |
| Font | A font family list (the project loads the font). |
| Text size | `small`, `medium` (the default), `large` or `x-large`: the whole admin grows or shrinks with it (15, 16, 17 or 18px with the browser's default). |
| Extra CSS | Anything else, with the `--baton-*` variables below. |

Baton derives the shades of the colors (hover, subtle backgrounds, lighter links on a dark background), so one color works in both themes; the dark versions, when given, replace them in the dark theme. The sidebar takes light text on a dark color and dark text on a light one; without its dark version, the dark theme has the same color darkened. So do the boxes: give them a light color, their headers follow it a step darker (a step lighter in the dark theme).

**In the admin:** *Baton → Admin themes* (`BatonTheme`). The active one applies to every page. Its change form shows the whole page in the theme being edited, and previews every value, the extra CSS too, while it changes.

![A theme being edited, light and dark](docs/screenshots/theme.png)

**In the settings:** `BATON["THEME"]`, with the keys `PRIMARY`, `ACCENT`, `PRIMARY_DARK`, `ACCENT_DARK`, `SIDEBAR`, `SIDEBAR_DARK`, `SURFACE`, `SURFACE_DARK`, `RADIUS`, `DENSITY`, `FONT`, `FONT_SIZE` and `CSS`. An active `BatonTheme` replaces each value it has. Invalid colors and fonts are ignored.

```python
"THEME": {
    "PRIMARY": "#0f766e",
    "ACCENT": "#0e7490",
    "SIDEBAR": "#0b3a46",
    "RADIUS": "large",
    "CSS": ":root { --baton-header-bg: #e3f1f5; }",
},
```

**CSS variables.** The extra CSS (or a stylesheet of the project) redefines these variables, under `:root` for the light theme and `:root[data-theme='dark']` for the dark one:

| Variables | What they set |
|---|---|
| `--baton-canvas`, `--baton-surface`, `--baton-muted`, `--baton-inset` | the backgrounds of the page and of the boxes |
| `--baton-overlay` | popovers, dialogs, the palette |
| `--baton-header-bg`, `--baton-underline` | the header, the line under the current tab |
| `--baton-fg`, `--baton-fg-muted`, `--baton-fg-subtle` | text |
| `--baton-border`, `--baton-border-muted`, `--baton-border-strong`, `--baton-control-border` | borders, the box of checkboxes |
| `--baton-btn-bg`, `--baton-btn-hover`, `--baton-btn-border` | buttons |
| `--baton-hover`, `--baton-selected`, `--baton-counter-bg` | hover, selection, counters |
| `--baton-sidebar-bg`, `--baton-sidebar-fg`, `--baton-sidebar-fg-muted`, `--baton-sidebar-border`, `--baton-sidebar-hover`, `--baton-sidebar-active-bg`, `--baton-sidebar-active-fg`, `--baton-sidebar-overlay` | the sidebar: its own colors, which replace the ones of the page inside it (the sidebar color of the theme sets them all) |
| `--baton-success`, `--baton-warning`, `--baton-danger`, `--baton-info` | status colors |
| `--baton-radius`, `--baton-font-sans`, `--baton-font-mono`, `--baton-font-size` | the radius scale, the fonts, the size of the text (of the root: everything in rem follows) |

The full list, with Baton's values, is in [`theme.css`](baton/static/baton/app/src/styles/theme.css).

**Templates of your own** (includes, custom pages) can use Baton's components: `b-btn`, `b-btn-primary`, `b-btn-danger`, `b-input`, `b-select`, `b-card`, `b-badge`, `b-tag`, `b-kbd`, and the icons with `{% load baton_tags %}{% baton_icon "name" "classes" %}`.

## <a name="navigation">🧭 Navigation</a>

* **Command palette:** Ctrl+K / Cmd+K, the search field of the header, or `/` where the page has no search of its own. It finds the pages of the menu and of the admin, "Add …" for the models the user can add, the objects they changed lately, the pinned pages, your `SEARCH_FIELD`, and commands (theme, sidebar, view site, change password, keyboard shortcuts, log out). Arrows to move, Enter to go.

    ![The command palette](docs/screenshots/palette-light.png)

* **Breadcrumbs** in the header. Beside the model, a button switches between the models of its app; on a change form, beside the object, one switches between the objects of the model: the first 20, and a search with the `search_fields` of its admin.
* **Pinned and recent pages:** the pin next to the title of a list or of a form keeps the page at the top of the sidebar; the last pages visited are there too. The browser keeps them, and shows them in the current language. A page of your own takes part when its template renders `{% baton_page_meta label detail as page_meta %}{{ page_meta|json_script:"baton-page" }}`, and a button with `data-baton-pin` pins it (see the [navigation docs](docs/navigation.rst)).
* **Sidebar:** collapses to a rail of icons on wide screens, becomes a drawer on small ones. The browser keeps the choices of each user in `localStorage`: `baton-pinned`, `baton-recent`, `baton-sidebar`, `baton-sections`, `baton-theme`.
* **Language:** with more than one language in `LANGUAGES` and `path("i18n/", include("django.conf.urls.i18n"))` in the URLs, the footer has a choice of the language.
* **Keyboard shortcuts:** `?` (or "Keyboard shortcuts" in the palette) lists them.
* **Dashboard:** a greeting, "Add …" for the models you added objects to lately, the apps as boxes with "Add" on their models, and your recent actions; a superuser sees everyone's, with who did them. Widgets of your own go above the apps: put them in a template `baton/dashboard.html` of your project (in an app listed before `baton`, or in a directory of `TEMPLATES['DIRS']`). It gets the context of the index (`request`, `user`, `app_list`), and can use Baton's components:

    ```django
    {# templates/baton/dashboard.html #}
    <div class="mb-6 grid gap-3 sm:grid-cols-3">
      <div class="b-card p-4">…</div>
    </div>
    ```
* **Dashboard tabs** (`DASHBOARD_TABS`): the tabs are yours, in your order, with your labels and contents; Baton has none of its own and puts nothing in them. Each tab has a `label`, an optional Lucide `icon`, and its content: a `template` of your project, drawn with the context of the page and the variables of its `context`, or the apps (`"apps": True`). Without a tab of the apps they are not on the dashboard (the sidebar lists them anyway). A `"lazy": True` tab loads when it opens, so the dashboard does not wait for it; the scripts in its template do not run. A tab can be for some users only: `"perms"`, a list of permissions (one of them is enough, as in `MENU`), and `"visible"`, a function of the request or its dotted path; a user who may see none of the tabs gets the apps. One tab alone shows without the bar; without tabs the dashboard shows the apps. Something embedded in a tab can follow the theme of the admin with the `baton:theme` event (see [JavaScript](#javascript)); `{% baton_ai_stats %}` fits in a tab too.

    ```python
    BATON = {
        "DASHBOARD_TABS": [
            {"label": _("Traffic"), "icon": "chart-line", "template": "admin/dashboard/traffic.html",
             "context": {"report_url": os.getenv("TRAFFIC_REPORT_URL")}},
            {"label": _("Search"), "icon": "search", "template": "search/admin/semantic_search_status.html", "lazy": True,
             "perms": ["search.view_index"]},
            {"label": "AI", "icon": "sparkles", "template": "admin/dashboard/ai.html", "lazy": True,
             "visible": "dashboard.visibility.not_a_guest"},  # a function of the request
            {"label": _("Applications"), "icon": "layout-grid", "apps": True},
        ],
    }
    ```
* **Deletions:** the confirmation lists what goes with the object, as links: the links of a many-to-many relation show the object on the other side, the objects edited inline in another page link that page.
* **History** (`HISTORY`): for the superusers, every action of every user in the admin, read only, filtered by user, app, model, kind of action and date, and searched by object, details or user. The button "History" on the list of a model and on the page of an app opens it filtered by them. It is the model `baton.History` (Django's log under Baton's name): add it to `MENU` as `{"type": "model", "name": "history", "app": "baton"}`.

## <a name="changelist">📊 Changelist</a>

The list: the search above it, the filters in a drawer (the button "Filters", with the count of the active ones), the active filters as chips that remove them, a bar for the bulk actions while rows are selected, the yes / no values as icons, the pagination with the choice of the page size. The search field says, on hover, in which fields it looks (the `search_fields` of the admin, by their names: "Author › Last name").

![The filters drawer](docs/screenshots/filters-light.png)

### <a name="list-filters">List Filters</a>

Long filters (more than 8 choices) become a select by themselves. Baton also has:

**Input filters**, a text field:

```python
from baton.admin import InputFilter


class TitleFilter(InputFilter):
    parameter_name = "title"
    title = "title"

    def queryset(self, request, queryset):
        if self.value() is not None:
            return queryset.filter(title__icontains=self.value())
```

**Dropdown filters**, a select whatever the number of choices:

| Django | Baton |
|---|---|
| `SimpleListFilter` | `SimpleDropdownFilter` |
| `AllValuesFieldListFilter` | `DropdownFilter` |
| `ChoicesFieldListFilter` | `ChoicesDropdownFilter` |
| `RelatedFieldListFilter` | `RelatedDropdownFilter` |
| `RelatedOnlyFieldListFilter` | `RelatedOnlyDropdownFilter` |

```python
from baton.admin import ChoicesDropdownFilter, RelatedDropdownFilter

list_filter = (("status", ChoicesDropdownFilter), ("category", RelatedDropdownFilter))
```

**Multiple choice filters**, a list of checkboxes:

```python
from baton.admin import MultipleChoiceListFilter


class StatusFilter(MultipleChoiceListFilter):
    title = "status"
    parameter_name = "status__in"

    def lookups(self, request, model_admin):
        return News.Status.choices
```

### <a name="columns-and-page-size">Columns and Page Size</a>

* The button "Columns" hides and shows the columns of the list; the browser remembers the choice. `baton_cl_hidden_columns = ("datetime",)` hides some at first.
* `BatonListPerPageMixin` lets the user choose the page size among `list_per_page_choices`:

    ```python
    from baton.admin import BatonListPerPageMixin


    class NewsAdmin(BatonListPerPageMixin, admin.ModelAdmin):
        list_per_page = 20
        list_per_page_choices = [20, 50, 100]
    ```

    The choice is the `ps` parameter of the URL, taken only when it is one of the choices; put `list_per_page` among them, as it is the size of the first page. "Show all" of Django still works. An admin that has its own `get_changelist` returns `baton.admin.BatonChangeList` (or a subclass of it).

### <a name="changelist-includes">Changelist Includes</a>

Templates of your own in the list, with the context of the changelist:

```python
class NewsAdmin(admin.ModelAdmin):
    baton_cl_includes = [
        ("news/admin_cl_top.html", "top"),        # in the list, at the top
        ("news/admin_cl_below.html", "below"),    # below the list
    ]  # positions: top, bottom, above, below
    baton_cl_filters_includes = [
        ("news/admin_filters_top.html", "top"),   # in the filters drawer: top, bottom
    ]
    baton_cl_object_tools_include = ("news/admin_cl_tools.html", "left")  # an <li> of the tools: left, right
```

### <a name="changelist-row-attributes">Changelist Row Attributes</a>

`baton_cl_rows_attributes(request, cl)` returns a JSON object of HTML attributes for rows (or other elements) of the list; the keys are the primary keys of the objects:

```python
import json


class NewsAdmin(admin.ModelAdmin):
    def baton_cl_rows_attributes(self, request, cl):
        data = {}
        for news in cl.queryset.filter(published=False):
            data[news.pk] = {"class": "row-warning", "title": "Not published yet"}
        return json.dumps(data)
```

* `class` adds classes: `row-success`, `row-info`, `row-warning`, `row-danger` color the row (Baton 5's `table-*` classes still work).
* By default the attributes go to the row of the object, found by its checkbox of the actions: a list without `actions` has none, so give it a `selector`.
* `selector` finds other elements (a CSS selector, e.g. `".field-status"`), `getParent` the parent of each to change (default `tr`, `False` for the element itself). The other keys are attributes.

### <a name="sortable-changelist">Sortable Changelist</a>

Order the rows by dragging them, for a model ordered by an integer field:

```python
from baton.admin import BatonSortableMixin


class CategoryAdmin(BatonSortableMixin, admin.ModelAdmin):  # the mixin first
    list_display = ("name", "position")
    sortable_field = "position"
```

* The column of the field becomes a handle, with its value; without the field in `list_display` the handle is the first column. Its header orders the list by the field.
* Drag the row, or use the arrow keys on its handle. The order is saved at once, with `bulk_update` (no `save()` nor signals for the reordered objects): every object gets its number again, from 1, without gaps.
* The rows can be dragged while the list is ordered by the field, ascending. Ordered by another column, the handles are off and a notice above the list offers to order it by the field. With filters, a search or pages, the visible rows swap their places.
* With unsaved changes in `list_editable`, a drop is undone with a warning: the reload after the save would lose them.
* The field is read only in the form, new objects go to the end, and it cannot be in `list_editable`. Users without the change permission see the values only.
* System checks: `baton.E001` when `sortable_field` is not a field of the model, `baton.E002` when it is in `list_editable`, `baton.W001` when the admin (or the model) is not ordered by it.

## <a name="change-form">📝 Change Form</a>

The form: the fieldsets as boxes with their title and description above, the labels above the fields, the save bar at the bottom (Ctrl+S / Cmd+S saves and continues). After a failed save, the fields with an error are listed below the error note, each a link to its tab or inline row, and the first one is focused.

![A change form with tabs](docs/screenshots/changeform-light.png)

* The versions of a field in several languages (django-modeltranslation) share a row.
* Yes / no fields are a segmented control "No | Yes", and groups of radios (`radio_fields`) a segmented control of their choices.
* A counter of words and characters under every textarea; a preview of the uploaded images; the date and time fields with their shortcuts and a calendar in Baton's style.

### <a name="form-tabs">Form Tabs</a>

Tabs for fieldsets and inlines, from the classes of the fieldsets:

```python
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
```

* `order-N` on the first fieldset is the position of its own tab; `tab-fs-none` keeps a fieldset outside the tabs; the other fieldsets join the first tab.
* `baton_tab_icons` gives each tab a Lucide icon, keyed as the tabs (`main-tab`, `fs-NAME`, `inline-NAME`, `group-…`), or use a `tab-icon-NAME` class on a fieldset.
* A tab with errors opens first, and the hash of the URL keeps the tab (`#fs-flags`) across a "save and continue".

### <a name="form-includes">Form Includes</a>

Templates of your own around the fields of the form, with `original` in their context:

```python
class NewsAdmin(admin.ModelAdmin):
    baton_form_includes = [
        ("news/admin_title_hint.html", "title", "right"),
        ("news/admin_body_notes.html", "body", "above"),
    ]  # positions: top, bottom (in the row), above, below (around it), right (beside the field)
    baton_form_object_tools_include = ("news/admin_form_tools.html", "left")  # an <li> of the tools: left, right
```

Templates around the fields of a fieldset, chosen by one of its classes, and a tab made of a template: a fieldset without fields shows only its templates.

```python
class NewsAdmin(admin.ModelAdmin):
    fieldsets = (
        ("Main", {"fields": ("title", "body"), "classes": ("baton-tabs-init", "baton-tab-fs-stats")}),
        ("Stats", {"fields": (), "classes": ("tab-fs-stats",)}),
    )
    baton_fieldset_includes = [
        ("news/admin_stats.html", "tab-fs-stats", "bottom"),
    ]  # positions: top (before the fields), bottom (after them)
```

### <a name="inlines">Inlines</a>

* Each object of a stacked inline is a box of its own, with a header: its name, a summary of its fields, a toggle and a menu (delete, restore, move). Tabular inlines keep their table, with the same menu.
* `classes = ("collapse-entry",)` starts the existing objects collapsed, `"expand-first"` keeps the first one open; the new ones and the ones with errors stay open.
* An editable `position`, `sort_order` or `order` field is hidden and the objects move by dragging, with the arrow keys or with Move up / Move down. The model orders by that field. Moving an object moves its box in the page, which reloads the iframes in it: a rich text editor that writes its field only on submit loses the text typed since the page opened. An editor that keeps its field up to date as it changes loses nothing; with the others, save before moving the objects.

## <a name="baton-ai">🤖 Baton AI</a>

Baton AI (a subscription of [baton.sqrt64.it](https://baton.sqrt64.it)) adds to the forms:

* **Translations** of the fields of django-modeltranslation: the button "Translate" fills the empty languages.
* **Corrections:** a button on the right of the text fields (or Ctrl/Cmd + click on the field) proposes a corrected text, with the differences.
* **Summaries** of a field into another (`baton_summarize_fields`).
* **Tag suggestions** for a tag field from the other fields (`baton_tag_suggestion_fields`).
* **Images:** generation, and alt text from the image (`BatonAiImageField`, with a subject to crop around).

```python
BATON = {
    "BATON_CLIENT_ID": os.getenv("BATON_CLIENT_ID"),
    "BATON_CLIENT_SECRET": os.getenv("BATON_CLIENT_SECRET"),
    "AI": {
        "ENABLE_TRANSLATIONS": True,
        "ENABLE_CORRECTIONS": True,
        "ENABLE_IMAGE_GENERATION": True,
        # an id of the catalog of the service, provider:model: there is no
        # default model, a feature without one is off
        "TRANSLATIONS_MODEL": "infomaniak:vendor/model",
        "CORRECTIONS_MODEL": "infomaniak:vendor/model",
        "IMAGES_MODEL": "openai:image-model",
        # the fields with corrections: by default the textareas and the text inputs
        # whose name is not of names, slugs, codes, urls, emails or passwords
        "CORRECTION_SELECTORS": ["textarea", "input[type=text]:not([name*=slug])"],
    },
}
```

A field with `spellcheck="false"` never gets the correction. The models are only the ones of the catalog of the service, configured in its admin, which Baton asks for (cached, free of credit): ids with their provider, `provider:model`, or a code that works when one provider alone has it. There is no default model: a feature without one is off, its buttons are not shown. They can also come from a function: `"MODELS": "myapp.ai.models_config"`. A model that cannot be used stays chosen: a warning below the title of the page says so, and only its feature is off. Errors and empty answers show as toasts.

**Stats:** `{% baton_ai_stats %}` shows the use of Baton AI in the last 15 days: the cost of each day by feature, the requests and the cost of each feature, the credit left. Put it in a tab of the dashboard (`DASHBOARD_TABS`, better a lazy one: the stats are a request to the service) or in a template of yours.

![The stats of Baton AI](docs/screenshots/ai-stats-light.png)

**Rich text editors** take part through an editor adapter. [django-editor-js](https://github.com/otto-torino/django-editor-js) (`dj-editor-js`) brings its own and works out of the box: it is the editor we recommend. For others (TinyMCE, CKEditor…), an adapter in a static file loaded by the `Media` of the admin registers with `Baton.AI.registerEditorAdapter({...})`.

Everything about Baton AI, the summaries, the tags, the images and the adapters (with examples for TinyMCE and CKEditor) is in the [AI documentation](docs/ai.rst).

## <a name="javascript">🧩 JavaScript</a>

Baton loads one script in the `<head>`: `window.Baton` exists right away, so the scripts of a project (in the `extrahead` block, or in the `Media` of an admin) configure it, and Baton starts by itself once the page is parsed.

**Events**, with `Baton.Dispatcher.register(event, callback)`: the callback gets the data of the event. `register` returns a function that removes the callback (as `Baton.Dispatcher.unregister(event, callback)` does). The one-off events, `onReady`, `onMenuReady` and `onTabsReady`, also call at once a callback registered after them; the others reach only the callbacks registered before they happen:

| Event | When | Data |
|---|---|---|
| `onReady` | Baton is ready | `{ page }` |
| `onMenuReady` | the menu is ready | |
| `onTabsReady` | the tabs of the form are ready | `{ tabs }` |
| `onTabChanged` | a tab is shown | `{ tabId, panel }` |
| `onSidebarToggle` | the sidebar collapses or expands | `{ collapsed }` |
| `onPinnedChange` | a page is pinned or unpinned | `{ pinned }` |
| `onPaletteOpen`, `onPaletteRun` | the palette opens, runs an item | |

```js
Baton.Dispatcher.register('onReady', ({ page }) => {
  if (page === 'change_form') console.log('a change form')
})
```

Two events on `document` too: `baton:theme` when the theme changes (`event.detail.theme`, `light` or `dark`) and `baton:pinned` when the pinned pages change.

**The page**: `Baton.page()` returns its type: `dashboard`, `app_index`, `changelist`, `add_form`, `change_form`, `changehistory`, `delete_confirmation`, `login`, `logout`, `password_change`, `password_change_success`, `admindocs` or `default`. `Baton.detectPageHook = (detect) => …` gives a type to pages of your own.

**Toasts:** `Baton.notify(level, message, { timeout })`, with `level` among `debug`, `info`, `success`, `warning`, `error`; the message is text, not HTML, and it returns the toast. Success, info and debug toasts go away after 5 seconds, not while the pointer or the focus is on them; warnings and errors stay until closed. `timeout` changes the time, in milliseconds (`0`: until closed). The toasts sit at the bottom right, above the save bar of a change form; the messages of Django become toasts too with `MESSAGES_TOASTS`.

**Dialogs:** `Baton.Modal`, a native `<dialog>`:

```js
const modal = new Baton.Modal({
  title: 'Export',
  content: '<p>Export the selected rows?</p>',  // or url: '/admin/export/'
  actionBtnLabel: 'Export',
  actionBtnCb: (event, modal) => { /* … */ modal.close() },
  size: 'md',  // sm, md, lg, xl
})
modal.open()
```

**The change form:** `Baton.changeForm.hasUnsavedChanges()` tells whether the form has changes not saved yet (the ones the save bar marks), `Baton.changeForm.leave(url)` goes to another page without the warning of the browser (`CONFIRM_UNSAVED_CHANGES`): for a link of your own that asks first, in a `Baton.Modal`, and then leaves.

**The palette:** `Baton.palette.register({ label, url, group, detail, keywords })`, or `action: () => …` instead of `url`.

**Icons:** `Baton.icon('name', 'classes')` returns the svg of a Lucide icon among the ones Baton bundles.

**Translations:** `Baton.translations = { key: 'text' }` replaces a string of Baton's JS (see `baton/i18n.py` for the keys). By language, as in Baton 5, works too: `{ it: { close: 'Chiudi' }, en: { … } }`, for the language of the page (or its base language: `it` for `it-ch`).

## <a name="translations">🌐 Translations</a>

Baton is translated in Italian, Spanish and Persian; the strings of its JS are translated by Django too, in the same catalogs. Persian and the other right-to-left languages get a mirrored layout.

## <a name="content-security-policy">🔒 Content Security Policy</a>

Baton runs under a nonce based [Content Security Policy](https://docs.djangoproject.com/en/stable/ref/csp/): enable `django.middleware.csp.ContentSecurityPolicyMiddleware` and the `django.template.context_processors.csp` context processor, and allow `CSP.NONCE` in `script-src` and `style-src`. Baton puts the nonce on its scripts and styles; in your templates add `{% if csp_nonce is not None %} nonce="{{ csp_nonce }}"{% endif %}` to the `<script>` and `<style>` you write, or better load files. Something of another host in a tab of the dashboard (a frame, a script) needs that host in `frame-src` or `script-src`. See the [CSP docs](docs/csp.rst) for a complete policy.

## <a name="tests">🧪 Tests</a>

The `testapp` directory is a Django project with Baton, for the development and the tests:

```bash
cd testapp/app
python manage.py test app.tests.test_config app.tests.test_views app.tests.test_urls app.tests.test_theme   # unit
pip install -r ../requirements-e2e.txt && python -m playwright install --with-deps chromium
python manage.py test app.tests.test_e2e_index app.tests.test_e2e_menu   # end-to-end, with Playwright
```

The end-to-end tests start their own server, with the data of `app/fixtures/e2e.json`. The full list is in `.github/workflows/tests.yml`.

## <a name="development">💻 Development</a>

```bash
cd testapp
python3 -m venv .virtualenv && source .virtualenv/bin/activate
pip install -e .. Django -r test-requirements.txt
cd app && python manage.py migrate && python manage.py runserver   # user admin, password admin
```

`BATON_AI_DEMO=1 python manage.py runserver` shows the stats of Baton AI in the AI tab of the dashboard on made-up data, without an account.

The frontend is in `baton/static/baton/app` (Vite, Tailwind CSS 4, plain JavaScript):

```bash
cd baton/static/baton/app
npm install
npm run watch   # rebuild dist/baton.js and dist/baton.css on every change
npm run dev     # the same, with the server of the testapp
npm run lint
npm run build   # the production build
```

The Python code is type checked with `PYTHONPATH=. mypy` from the root; the documentation builds with `pip install invoke sphinx_rtd_theme && invoke docs`. The screenshots of the documentation are shot on the data of the e2e fixture, the same at each run: `BATON_DOCS_SCREENSHOTS=1 python manage.py test --noinput app.tests.docs_screenshots` from `testapp/app` writes them in `docs/screenshots`.

## <a name="contributing">🤝 Contributing</a>

Read [CONTRIBUTING.md](CONTRIBUTING.md) for the code of conduct and the process for submitting pull requests.

## <a name="star-history">🌟 Star History</a>

[![Star History Chart](https://api.star-history.com/svg?repos=otto-torino/django-baton&type=Date)](https://star-history.com/#otto-torino/django-baton&Date)
