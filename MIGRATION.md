# Migrating to Baton 6

Baton 6 is a rewrite of the admin UI: a new design, server-rendered markup
(Baton now overrides Django's admin templates), Tailwind CSS instead of
Bootstrap, and no jQuery in Baton's own code. This is the guide for 6.0: the
steps first, then every change in detail. It was tried on a real project, and
from Baton 4 as well as Baton 5; if your project needs something it does not
say, please [open an issue](https://github.com/otto-torino/django-baton/issues).

## Before you start

- Baton 6 needs **Django 6.1** or later, and so **Python 3.12** or later: it
  overrides the admin templates and follows the markup of Django 6.1. Projects
  that stay on an older Django stay on Baton 5: pin it, `django-baton<6`, or an
  upgrade of Baton would upgrade Django too.
- From an older Django, upgrade in **two steps**: first Django 6.1 (and your
  other packages) with Baton 5, which supports Django 4.2 to 6.1, then Baton 6
  on the same Django. The errors of the two jumps do not mix.
- What does not change: the order of `INSTALLED_APPS` (`baton` before
  `django.contrib.admin`, `baton.autodiscover` last), `admin` imported from
  `baton.autodiscover` in `urls.py`, `path("baton/", include("baton.urls"))`,
  the options of your `ModelAdmin`s (tabs as classes of the fieldsets, the
  includes, the filters, `baton_summarize_fields`…), `BatonAiImageField`.

## Step by step

1. Install the version and migrate:

   ```bash
   pip install --pre "django-baton==6.0.0b2"
   python manage.py migrate   # 0003_structured_theme, 0005_history
   ```

2. **`admin/base_site.html`**: make it extend Baton's and keep only what is
   yours. Remove the scripts and styles of Baton (`baton.min.js`,
   `init_baton.js`, the `baton-config` JSON, the theme script, the Material
   Symbols font, `{% baton_theme %}`), the `title` block, and the `footer` block
   with `{% footer %}`: Baton's `base_site.html` does all of it. A logo goes in
   `SITE_HEADER` (step 3), not in a `branding` block. What is left:

   ```django
   {% extends "admin/base_site.html" %}
   {% load static %}
   {% block extrahead %}
     {{ block.super }}
     <link rel="stylesheet" href="{% static 'myproject/admin.css' %}">
     <script src="{% static 'myproject/admin.js' %}"></script>
   {% endblock %}
   ```

   (A template can extend the template with its own name: Django resolves it
   to the next one, Baton's.) Inline `<script>`s still run, but not under a
   Content Security Policy: prefer static files, see the CSP docs.
3. **Settings**: go through the table below. `SITE_HEADER` deserves a look:
   the header is now light, and the same `SITE_HEADER` is the brand of the
   header and of the login, with an image for each theme:

   ```python
   "SITE_HEADER": (
       '<img class="baton-logo-light" src="/static/img/logo-dark-text.png" alt="ACME">'
       '<img class="baton-logo-dark" src="/static/img/logo-white.png" alt="ACME">'
   ),
   ```

4. **`admin/index.html`**: if the project overrides it, remove it. It would
   replace Baton's dashboard (the greeting, the tabs, the recent actions); its
   content goes in the tabs of `DASHBOARD_TABS` or in `baton/dashboard.html`,
   see [Dashboard](#dashboard-and-secondary-pages). A tab that differs by user
   is a template with an `{% if request.user… %}`.
5. **JavaScript**: `Baton.jQuery` is gone, use `django.jQuery`; a rich text
   editor takes part in the AI tools through an adapter (CKEditor 4 needs one);
   `Baton.Modal` does not run the scripts of the html it loads. See
   [JavaScript](#javascript) and [AI tools](#ai-tools-and-batonmodal).
6. **Templates of the project**: Bootstrap and Font Awesome are not loaded any
   more. Every `btn`, `d-flex`, `row`/`col-*`, `card`, collapse, dropdown and
   `<i class="fa …">` in your admin templates (and in the html your
   `list_display` methods build) needs rewriting: see
   [Bootstrap in your templates](#bootstrap-in-your-templates).
7. **CSS of the project**: the dark theme is `html[data-theme="dark"]`, no
   longer `html[data-bs-theme="dark"]`; the `--bs-baton-*` variables are now
   `--baton-*` ([Styles and theming](#styles-and-theming)).
8. **Look at every page** of the admin, with the browser console open: the
   custom pages, the widgets, the dashboard, the login, in both themes.

## Settings

| Setting | In Baton 6 | What to do |
|---|---|---|
| `SITE_HEADER` | the brand of the light header and of the login | an image for each theme (step 3) |
| `MENU` icons | Lucide names | rename them; the Material names of Baton 5 and the Font Awesome classes of Baton 4 (`fa fa-user`) are mapped where possible |
| `MENU_TITLE` | gone | remove: the sections of the menu have their own titles |
| `MENU_ALWAYS_COLLAPSED` | the default only, until the user chooses | nothing |
| `COLLAPSABLE_USER_AREA`, `GRAVATAR_ENABLED`, `GRAVATAR_DEFAULT_IMG` | gone | remove: the avatar is the initial of the user |
| `CHANGELIST_FILTERS_IN_MODAL`, `CHANGELIST_FILTERS_ALWAYS_OPEN`, `CHANGELIST_FILTERS_FORM` | gone | remove: the filters are in a drawer |
| `ANALYTICS`, `AI['DASHBOARD_TEMPLATES']` | gone (from 5.14) | `DASHBOARD_TABS` |
| `SEARCH_FIELD` | its results are in the command palette | nothing |
| `AI['DYNAMIC_MODELS']`, `baton.ai.AIModels` | gone: the models come only from the catalog of the service | remove them; the `*_MODEL` are ids of the catalog |
| `AI['CORRECTION_SELECTORS']` | the default leaves out names, slugs, codes, URLs | nothing, or set your own |
| `DASHBOARD_TABS`, `THEME`, `HISTORY`, `GROUP_TRANSLATED_FIELDS`, `MENU_SECTIONS_ALWAYS_OPEN`, `SELECT_SEARCH_THRESHOLD` | new | optional, see the README |

## Bootstrap in your templates

Baton 6 has no Bootstrap and no Font Awesome. Templates of a project
(includes, custom pages, widgets) use Baton's `b-*` components and the Tailwind
utilities its stylesheet always contains (the `@source inline` lines of
`src/styles/baton.css`); other Tailwind classes exist only if Baton happens to
use them, so anything else goes in a CSS file of yours.

| Bootstrap | Baton 6 |
|---|---|
| `btn btn-secondary`, `btn btn-sm` | `b-btn`, `b-btn b-btn-sm` |
| `btn btn-primary`, `btn btn-danger` | `b-btn b-btn-primary`, `b-btn b-btn-danger` |
| an icon-only `btn` | `b-btn b-btn-ghost b-btn-icon b-btn-sm`, with an `aria-label` |
| `form-control`, `form-select` | `b-input`, `b-select` |
| `card`, `card-body` | `b-card`, with `p-4` inside |
| `badge` | `b-badge` (or `b-tag`) |
| `alert alert-danger` | Django's `errornote`, or a toast (`Baton.notify`) |
| `collapse`, accordion (`data-bs-toggle`) | `<details>` and `<summary>`: no script |
| `dropdown` | `<details>`, or a `<select>` |
| `modal` | `Baton.Modal` |
| `d-flex`, `d-block`, `d-none` | `flex`, `block`, `hidden` |
| `justify-content-between`, `align-items-center`, `flex-column` | `justify-between`, `items-center`, `flex-col` |
| `row` and `col-md-6` | `grid md:grid-cols-2 gap-4` |
| `me-2`, `ms-2`, `mx-4`, `p-3`… | the same names, from 0 to 8 |
| `text-truncate`, `fw-bold` | `truncate`, `font-semibold` |
| `img-fluid`, `w-100` | `w-full`, or a rule of yours (`max-width: 100%`) |
| `<i class="fa fa-pen">` | `{% load baton_tags %}{% baton_icon "pencil" "size-4" %}` ([Lucide](https://lucide.dev/icons/) names) |
| the same in Python (`list_display`, `format_html`) | `from baton.icons import render_icon`; `render_icon("pencil", "size-4")` |

An object tool of yours (`object-tools-items`, `baton_*_object_tools_include`)
is an `<li>` with a link, as Django's: it gets the look of the others.

## From Baton 4

Everything in this guide applies; in addition:

- Baton 4 loaded Font Awesome: the `fa` icons of your templates disappear, see
  the table above. The `fa` classes of `MENU` are mapped onto Lucide icons.
- `{% footer %}` in the `footer` block of `admin/base_site.html` came from
  Baton: remove the block, Baton's `base_site.html` has it.
- The theme attribute of Baton 4 and 5, `data-bs-theme`, is now `data-theme`.

## Every change, in detail

The sections below list every change, area by area. Those marked *(new)* add
something and ask nothing of a project.

### Templates

- Everything Baton needs (stylesheet, script, configuration, theme) is in
  `admin/base.html`. A project's `admin/base_site.html` no longer loads
  `baton/app/dist/baton.min.js`, `baton/js_snippets/init_baton.js`, the
  Material Symbols font, the theme script or `{% baton_theme %}`: it extends
  Baton's one and fills only the blocks it changes (step 2 above). Its
  `title` and `footer` blocks come from Baton's `base_site.html`.
- `init_baton.js` is gone: Baton starts by itself once the page is parsed.
- The `baton-startup-overlay` and the hidden-until-ready body are gone: the page
  is styled from the first paint.
- `admin/base.html` keeps Django's blocks (`branding`, `usertools`,
  `welcome-msg`, `userlinks`, `nav-global`, `breadcrumbs`, `messages`,
  `pretitle`, `content_title`, `content_subtitle`, `object-tools`, `content`,
  `sidebar`, `footer`, `extrastyle`, `extrahead`, `extrabody`), but `stylesheet`,
  `stylesheet_rtl`, `dark-mode-vars`, `responsive` and `nav-sidebar` no longer
  output anything: Django's admin stylesheets are not loaded.
- The layout: a full-width header (brand, breadcrumbs, the
  user menu behind the avatar), the sidebar under it, the footer full-width
  below the content.
- `userlinks` is rendered inside the user menu (the avatar in the header):
  links in it get the `b-menu-item` class to look like the others.
- The sidebar menu is rendered by the server, in the `baton_menu` block
  (`{% baton_menu %}`): no request after the page load, and `onMenuReady` fires
  with `onReady`. Django's `nav-sidebar` block is not used (Django's index
  empties it).
- The sidebar collapses to a rail of icons with the button at its bottom; the
  choice is stored in `localStorage['baton-sidebar']`. `MENU_ALWAYS_COLLAPSED`
  now only sets the default, until the user chooses.
- `MENU_TITLE` is gone: the sections of the menu have their own titles.
- The choice of the language is in the footer, no longer in the sidebar. It
  shows with more than one language in `LANGUAGES` and Django's `set_language`
  view in the URLs (`path("i18n/", include("django.conf.urls.i18n"))`).
- `COLLAPSABLE_USER_AREA`, `GRAVATAR_ENABLED` and `GRAVATAR_DEFAULT_IMG` are
  gone, with the view `baton-gravatar-json` (`/baton/gravatar/`): the avatar
  shows the initial of the user.
- `MENU` voices: the icons are Lucide names (the Material ones of Baton 5 and
  the Font Awesome classes of Baton 4, `fa fa-user`, are mapped where
  possible). A top-level voice without an icon gets one by its
  type. `GetAppListJsonView` still returns the menu as JSON, built by
  `baton.menu.MenuBuilder`; its `get_menu` hook is gone.

### Styles and theming

- Bootstrap is gone, and with it every Bootstrap class in Baton's markup.
- The header is light in the light theme (it was dark): in `SITE_HEADER`, the
  image with class `baton-logo-light` shows in the light theme and wants a
  dark logo, the one with `baton-logo-dark` shows in the dark theme and wants
  a light logo. The default does so (`logo_dark.png` for the light theme,
  `logo.png` for the dark one); a project that copied the Baton 5 default swaps
  the two. Give the images an `alt` with the name of the site.
- `baton/static/baton/css/root.css` and its ~146 `--bs-baton-*` variables are
  gone. The theme is now a short list of `--baton-*` variables, redefined by a
  project to change the look (in light and dark, see
  `baton/static/baton/app/src/styles/theme.css`):

  | Variable | What it sets |
  |---|---|
  | `--baton-primary`, `--baton-primary-hover`, `--baton-primary-fg` | the primary action (green) |
  | `--baton-accent`, `--baton-link` | links, focus and selection (blue) |
  | `--baton-radius` | the corner radius scale |
  | `--baton-font-sans`, `--baton-font-mono` | the fonts (the system ones by default) |
  | `--baton-canvas`, `--baton-surface`, `--baton-muted`, `--baton-hover`, `--baton-selected` | backgrounds |
  | `--baton-overlay` | popovers, dialogs and the palette, above the page |
  | `--baton-header-bg`, `--baton-underline` | the header, the line under the current tab |
  | `--baton-btn-bg`, `--baton-btn-hover`, `--baton-btn-border` | buttons |
  | `--baton-border`, `--baton-border-muted` | borders |
  | `--baton-fg`, `--baton-fg-muted`, `--baton-fg-subtle` | text |
  | `--baton-sidebar-bg`, `--baton-sidebar-fg`, `--baton-sidebar-fg-muted`, `--baton-sidebar-border`, `--baton-sidebar-hover`, `--baton-sidebar-active-bg`, `--baton-sidebar-overlay` | the sidebar: its own colors (the ones of the page by default), which replace those of the page inside it, so a sidebar can be dark on a light page |
  | `--baton-success`, `--baton-warning`, `--baton-danger`, `--baton-info` | status colors |

  For the dark theme, redefine them under `:root[data-theme='dark']`.
- `BatonTheme` is structured: a primary color (the main buttons), an accent
  color (links, focus, selection), optionally their versions for the dark
  theme (`primary_dark`, `accent_dark`; empty, the light ones), a corner radius (`none`, `small`,
  `medium`, `large`), a density (`comfortable`, `compact`), a font and an
  extra CSS. Baton derives the shades of the two colors for both themes (hover,
  subtle backgrounds, lighter links in the dark theme). Its change form
  shows the whole page in the theme being edited (active or not), and previews
  the values and the extra CSS while they change. The field `theme` is now
  `css` ("extra CSS"), added *on top of* Baton's styles: it only needs the
  variables it changes.
- The same values can be set in the settings, `BATON['THEME']` (`PRIMARY`,
  `ACCENT`, `PRIMARY_DARK`, `ACCENT_DARK`, `RADIUS`, `DENSITY`, `FONT`, `CSS`); an active `BatonTheme`
  replaces each value it has. Invalid colors and fonts are ignored.
- The migration `0003_structured_theme` moves the CSS of the existing themes
  to the extra CSS and deactivates the active theme when it was written for
  Baton 5 (it uses `--bs-baton-*`): such themes also redefine variables of
  Django on `:root` (`--body-bg`, `--darkened-bg`…) and break the dark theme.
  Rewrite them with the fields above, or with the `--baton-*` variables.
- `{% baton_theme %}` is now a simple tag returning the theme (`{% baton_theme
  as theme %}`), used by `admin/base.html`; it no longer renders the `<style>`.
- The theme attribute is `html[data-theme]` (light or dark, the resolved
  value), as in Django, instead of `html[data-bs-theme]`. The user's choice
  (`light`, `dark` or `auto`) stays in `localStorage['baton-theme']` and is
  mirrored in `html[data-theme-preference]`.
- Icons are Lucide icons, inlined as svg with `{% baton_icon "name" %}`, instead
  of the Material Symbols font loaded from Google. The common Material names of
  Baton 5 menus and the Font Awesome classes of Baton 4 menus (`fa fa-user`,
  `fa-solid fa-gear`) are mapped (see `baton/icons.py`); others fall back to a
  placeholder icon. Font Awesome is not loaded: an `<i class="fa …">` in a
  template of the project shows nothing, use `{% baton_icon "name" %}`.
- A light and a dark theme, with the system fonts: Baton makes no request to
  Google any more.
- Templates of a project (includes, custom pages) can use the `b-*` components
  (`b-btn`, `b-btn-primary`, `b-input`, `b-card`, `b-badge`, `b-tag`…) and a
  documented set of Tailwind utilities that Baton's stylesheet always contains
  (see the `@source inline` lines of `src/styles/baton.css`); other Tailwind
  classes exist only if Baton happens to use them.

### Changelist

- `CHANGELIST_FILTERS_IN_MODAL`, `CHANGELIST_FILTERS_ALWAYS_OPEN` and
  `CHANGELIST_FILTERS_FORM` are gone: the filters are in a side drawer, which
  opens again after each choice, and the active filters show above the list as
  chips that remove them.
- Long filters (more than 8 choices) become a select. `MultipleChoiceListFilter`
  works as a list of checkboxes.
- The dropdown filters (`SimpleDropdownFilter`, `DropdownFilter`,
  `ChoicesDropdownFilter`, `RelatedDropdownFilter`,
  `RelatedOnlyDropdownFilter`) are a select whatever the number of their
  choices; in Baton 5 they were a select from 3 choices.
- The bulk actions are in a bar that appears while rows are selected.
- The changelist includes (`baton_cl_includes`, `baton_cl_filters_includes`,
  `baton_cl_object_tools_include`) are rendered by the template, no longer
  moved by JS. Object tools includes are `<li>` items of the object tools list.
- `baton_cl_rows_attributes`: the `table-success`, `table-info`,
  `table-warning` and `table-danger` classes of Baton 5 still color the rows.

### JavaScript

- `baton.min.js` is now `baton/app/dist/baton.js`, with `baton.css` next to it.
- `Baton.jQuery` and `window.bootstrap` are gone. Django's own jQuery is still
  there for its widgets, as `django.jQuery`:

  ```js
  (function ($) {
    $(document).on('change', '#id_kind', function () { /* … */ })
  })(django.jQuery)
  ```

  - `django.jQuery` exists only where the admin loads its media (lists,
    forms). A page of your own that needs it loads Django's two files first:
    `{% static 'admin/js/vendor/jquery/jquery.js' %}` and
    `{% static 'admin/js/jquery.init.js' %}`.
  - A jQuery plugin that looks for a global `window.jQuery` when it loads (as
    plugins hung on `Baton.jQuery` did) gets a jQuery of its own, loaded before
    it in the `extrahead` block of `admin/base_site.html`.
- `Baton.Dispatcher` keeps `register(event, callback)` and `emit(event, data)`,
  but a callback gets only the data of the event (`callback(data)`), no longer
  its name first (`callback(eventName, data)`). A callback registered after
  `onReady`, `onMenuReady` or `onTabsReady` fired runs right away (the other
  events only reach the callbacks registered before them). `register` returns
  a function that removes the callback; `unregister(event, callback)` is new.
- `onNavbarReady` and `onMenuError` are gone: the header and the menu are
  rendered by the server, ready with the page (use `onReady`).
- `Baton.init()` is called by Baton itself; calling it again does nothing.
- `Baton.translations` overrides the strings of Baton's JS by key, flat
  (`{ close: 'Shut' }`) or by language as in Baton 5 (`{ en: { close: 'Shut' } }`).
  The strings themselves are translated by Django now (`baton/i18n.py`, the
  keys), in the catalogs of the other strings.
  - `lightTheme`, `darkTheme`, `collapseMenu` and `expandMenu` are now
    `themeLight`, `themeDark`, `collapseSidebar` and `expandSidebar`; the old
    keys still work.
  - Gone, as the text is in the templates now and Django translates it there:
    `filter`, `search`, `searchFields`, `columns`, `rowsPerPage`, `showAll`,
    `language`, `unsavedChangesAlert`, `cannotCopyToClipboardMessage`,
    `retrieveDataError`, and the strings of the AI stats chart (`Date`,
    `Count`, `Cost`, `TotalCost`, `TransApiCalls`, `TransApiCost`,
    `SummApiCalls`, `SummApiCost`, `CorrApiCalls`, `CorrApiCost`,
    `VisionApiCalls`, `VisionApiCost`, `ImagesApiCalls`, `ImagesApiCost`).
    To change them, translate them in the catalogs of your project
    (`LOCALE_PATHS`), which come before Baton's.
- `Baton.notify(level, message, { timeout })`: the toasts behave as in 5.14.1
  (success, info and debug go away after 5 seconds, warnings and errors stay),
  and `timeout` sets another time.
- Page types: `changehistory`, `delete_confirmation` and `app_index` join the
  list; `filer` (never returned) is gone.

### Change form

- The form is rendered by Baton's templates (`admin/change_form.html` extends
  Django's and redefines its blocks; `admin/includes/fieldset.html`,
  `baton/fieldline.html`): fieldsets are boxes, each field has its label
  above. The tabs are rendered by the server, with the same classes as before
  (`baton-tabs-init`, `baton-tab-fs-*`, `baton-tab-inline-*`,
  `baton-tab-group-*`, `order-N`, `tab-fs-none`) and the same ids in the hash
  (`#main-tab`, `#fs-content`…). `order-N` is the position of the main tab.
- New: `baton_tab_icons` on the ModelAdmin, a Lucide icon per tab, keyed as
  the tabs (`{"main-tab": "file-text", "inline-attachments": "paperclip"}`), or
  a `tab-icon-NAME` class on the fieldset of a tab.
- New: the versions of a field in several languages (django-modeltranslation)
  share a row, one column per language, the form as wide as the screen allows;
  when a column would be too narrow (18rem, 26rem for a textarea or an
  editor) they all go one under the other. `BATON['GROUP_TRANSLATED_FIELDS'] =
  False` keeps one row each.
- The form includes (`baton_form_includes`, `baton_form_object_tools_include`)
  are rendered by the templates, no longer moved by JS; object tools includes
  are `<li>` items.
- The JS no longer moves into a tab any element with a `tab-fs-NAME` class
  (a template added to the change form to make a tab of it): give the tab an
  empty fieldset (`"fields": ()`, class `tab-fs-NAME`) and the template to
  `baton_fieldset_includes = [("app/template.html", "tab-fs-NAME",
  "bottom")]` (positions `top` and `bottom`).
- The save bar is sticky at the bottom (`CHANGEFORM_FIXED_SUBMIT_ROW`) and
  shows when the form has unsaved changes; Ctrl+S / Cmd+S saves and continues.
- `onTabChanged` gets `{ tabId, panel }`; `onTabsReady` gets `{ tabs }`.
- After a failed save, the fields with an error are listed below Django's
  error note (`.baton-error-summary`), each a link to its tab or inline row.
- New: a select with more than 20 options (`SELECT_SEARCH_THRESHOLD`) opens
  a list with a search, the panel of the switches of the breadcrumbs. The
  `<select>` stays in the form, hidden, and is still what is submitted: a
  script that reads it or changes it (and fires `change`) goes on working.
  `data-baton-native-select` on a select keeps it native.

### Header

- The breadcrumbs are in the header, after the brand, without "Home" (the brand
  leads there) and without a slash before them.
- Beside the model in the breadcrumbs, a button switches between the models of
  its app, when the app has at least two
  models the user can see: `{% baton_model_switcher %}` in `admin/base.html`.
- On a change form, beside the object, a button switches between the objects
  of its model (when there are at least two): the first 20 in the order of the
  admin, and a search on the server with the search fields of the admin
  (`baton-object-switch`, staff only, with the permissions of the admin):
  `{% baton_object_switcher %}` in `admin/base.html`.
- A model voice of `MENU` without a `label` takes the name of the model (its
  `verbose_name_plural`, translated).

### Command palette *(new)*

- Ctrl+K / Cmd+K (or the search field of the header) opens a command palette:
  the pages of the menu and of the admin, "Add …" for the models the user can
  add, the objects they changed lately (the admin log), and commands (theme,
  sidebar, view site, change password, keyboard shortcuts, log out). `/` opens it too, where the
  page has no search of its own.
- `SEARCH_FIELD` no longer adds a search box to the sidebar: its results show
  in the palette, under "Search results", with its `label` beside them. The
  endpoint is called as before (`?text=…`, answering `{"length", "data":
  [{"label", "url", "icon"}]}`); the `icon` of the results is not used.
- `Baton.palette.register({ label, url | action, group, detail, keywords })`
  adds items of a project; `onPaletteOpen` and `onPaletteRun` are emitted.

### Login *(new look)*

- `admin/login.html` is Baton's: the brand and a title, the form in a box, a
  button to show the password; with `LOGIN_SPLASH`, its image fills the left
  half of wide screens. `#id_username`, `#id_password`, `#login-form` and the
  password reset link stay.

### Pinned and recent pages *(new)*

- The sidebar shows, above the menu, the pages the user pinned (the pin next
  to the title of a changelist or of a change form) and the last ones they
  visited. Both are kept by the browser (`localStorage['baton-pinned']`,
  `localStorage['baton-recent']`); the pinned pages are in the palette too.
- A page takes part when its template renders `json_script#baton-page`
  (`{% baton_page_meta label detail as meta %}{{ meta|json_script:"baton-page" }}`),
  as Baton's changelist and change form do. `onPinnedChange` is emitted.

### Sections of the sidebar *(new)*

- Every titled section of the sidebar opens and closes (the titles of `MENU`,
  Pinned and Recent), and the browser remembers how the user left each one
  (`localStorage['baton-sections']`). At first, a title heading the voices
  that follow it is open, a title with its own voices follows `default_open`,
  Pinned and Recent are closed; the section of the current page is open.
- `BATON['MENU_SECTIONS_ALWAYS_OPEN'] = True` keeps them all open, as plain
  headings.

### Dashboard and secondary pages

- A project that still overrides `admin/index.html` replaces Baton's
  dashboard with it: the greeting, the tabs and the recent actions go. Remove
  the override and move its content to `DASHBOARD_TABS` or
  `baton/dashboard.html`. A tab that differs by user is a template with an
  `{% if request.user… %}`; the inline scripts of a tab run when the tab is
  rendered with the page, not in a `"lazy"` one (as in a modal).
- Widgets of a project go above the apps of the dashboard, in its own
  `templates/baton/dashboard.html` (empty in Baton), instead of an override of
  `admin/index.html`.
- `{% baton_ai_stats %}` is drawn by the server: a chart in svg (the cost of
  each day stacked by feature, on a scale), the requests and the cost of each
  feature, the models. It loads no chart.js from a CDN
  and needs no script; it asks `BATON_AI_API_BASE_PATH` for the stats, with a
  timeout. Put it in a tab of the dashboard, see below.
- The copies of `admin/index.html` that added content to the dashboard
  (`{% baton_ai_stats %}`, a frame of analytics…) go: declare the tabs of the
  dashboard in `BATON['DASHBOARD_TABS']`, each with its label, icon and
  template (or the apps, `"apps": True`), and put that content in their
  templates. A `"lazy": True` tab loads when it opens.
- From 5.14: `BATON['ANALYTICS']` and `BATON['AI']['DASHBOARD_TEMPLATES']` are
  gone, with the fixed Analytics and AI tabs (Baton 5.15 has
  `DASHBOARD_TABS` too). The same dashboard, as tabs of your own, with the
  frame of the shared dashboard and `{% baton_ai_stats %}` in your templates:

  ```python
  "DASHBOARD_TABS": [
      {"label": _("Analytics"), "icon": "chart-line", "template": "admin/dashboard/analytics.html",
       "context": {"report_url": os.getenv("ANALYTICS_REPORT_URL")}},
      {"label": "AI", "icon": "sparkles", "template": "admin/dashboard/ai.html", "lazy": True},
  ],
  ```

- The dashboard greets the user, under the `INDEX_TITLE`, and shows the apps
  as boxes (`admin/app_list.html`, used by the index of each app too): each
  model with the icon of its menu voice and "Add" when allowed. The recent
  actions stay on the side; a superuser sees everyone's, with who did them.
- The history of every action of the admin, for the superusers
  (`BATON['HISTORY']`, on by default): the model `baton.History`, a proxy of
  Django's `LogEntry`, with its migration (`0005_history`: run `migrate`). In
  the menu built from the apps it shows under "Baton"; a custom `MENU` needs
  `{"type": "model", "name": "history", "app": "baton"}`. `False` leaves it out. For the
  superusers, the list of a model and the page of an app get a button
  "History", the history filtered by them.
- The delete confirmations are a "danger zone" box: the summary as counts,
  the objects folded away, a red button. They list what the deletion takes
  with it, not the object itself (it is the title). Baton replaces the
  `get_deleted_objects` of `django.contrib.admin.options` (`baton/deletion.py`):
  the rows of a many-to-many relation show the object they link to, the
  objects edited inline in another page link that page.
- The change history is a timeline; the password change, its confirmation and
  the logout page are in the new style (`registration/` templates).

### AI tools and Baton.Modal

- The models of Baton AI come only from the catalog of the service, the ones
  configured in its admin: Baton asks it which models it offers (cached, it
  costs no credit), and a model is an id with its provider, `provider:model`,
  or a code that works when one provider alone has it. The static lists are
  gone: `AI['DYNAMIC_MODELS']` and `baton.ai.AIModels` no longer exist, an
  import of `baton.ai` fails. Write the ids of the catalog in the `*_MODEL`
  settings (or return them from `MODELS`).
- There is no default model: a feature whose `*_MODEL` is not set is off (its
  buttons are not shown), where Baton 5 used a model of its own. Set the
  model of every feature you use.
- `Baton.Modal` keeps its options (`title`, `subtitle`, `content`, `url`,
  `hideFooter`, `showBackBtn`, `backBtnCb`, `actionBtnLabel`, `actionBtnCb`,
  `onUrlLoaded`, `size`, `onClose`) and methods (`open`, `close`, `toggle`,
  `update`, `destroy`), but it is a native `<dialog>` (class `baton-modal`)
  instead of a Bootstrap modal: `modalObj` and the Bootstrap instance are
  gone. Use `modal.element` (the dialog), `modal.body` and
  `modal.actionButton` instead of `modal.modalObj.find(…)`.
- `title` and `subtitle` are text (or an Element), no longer html. `content`
  is still the caller's html, or an Element. Scripts inside the html loaded
  from `url` do not run (as under a Content Security Policy): use
  `onUrlLoaded(modal)`. A page loaded in a modal that relied on its own
  scripts (a map, a widget) can run them there, where no CSP forbids it:

  ```js
  new Baton.Modal({
    url: previewUrl,
    onUrlLoaded: (modal) => {
      modal.body.querySelectorAll('script').forEach((old) => {
        const script = document.createElement('script')
        for (const { name, value } of old.attributes) script.setAttribute(name, value)
        script.text = old.text
        old.replaceWith(script)
      })
    },
  }).open()
  ```
- `update(options)` replaces the body only when it gets a new `content` or
  `url`, does not add a new click handler at each call (`actionBtnCb` and
  `backBtnCb` are called with `(event, modal)`), and replaces the size instead
  of adding it.
- The AI buttons are `<button>`s (`[data-baton-button]`) with Lucide icons
  instead of `<a href="#">` with Material Symbols: the spell check sits beside
  the label (in a `.baton-field-label-row`), no longer inside it; the summary
  button sits in the footer of the target field (`.baton-field-actions`); the
  other buttons go in a `.baton-ai-actions` row after their field.
- The default `CORRECTION_SELECTORS` leave out the text inputs whose name says
  they are not prose (`name`, `slug`, `code`, `url`, `email`, `password`: first
  and last names, usernames…) and the time fields; a field with
  `spellcheck="false"` never gets the spell check, whatever the selectors.
- The AI never uses `alert()`: errors, empty answers and missing sources are
  toasts (`Baton.notify`). The full-page spinner is gone: the button that
  started a request spins until the answer.
- The legacy hooks are gone: rich text editors take part through editor
  adapters only (`Baton.AI.registerEditorAdapter`, as django-editor-js does).
  Each hook is a method of the adapter:

  | Baton 5 hook | Adapter method |
  |---|---|
  | `Baton.AI.getEditorFieldsHook()` | `getFields()` |
  | `Baton.AI.getEditorFieldValueHook(fieldId)` | `getValue(fieldId)` |
  | `Baton.AI.setEditorFieldValueHook(fieldId, value)` | `setValue(fieldId, value)` |
  | `Baton.AI.setEditorFieldCorrectHook(fieldId, icon)` | `setCorrect(fieldId, icon)` |

  ```js
  Baton.AI.registerEditorAdapter({
    name: 'tinymce',
    getFields: () => tinyMCE.get().map((editor) => editor.id),
    getValue: (fieldId) => tinyMCE.get(fieldId)?.getContent(),
    setValue: (fieldId, value) => { const e = tinyMCE.get(fieldId); if (!e) return false; e.setContent(value); return true },
    setCorrect: (fieldId, icon) => { if (!tinyMCE.get(fieldId)) return false; document.getElementById(fieldId).parentElement.after(icon); return true },
  })
  ```

  An adapter may also give `getWidget(fieldId)` / `getFooter(fieldId)`, where
  the buttons of the field go. The icon given to `setCorrect` is an Element (it
  was a jQuery object).

  The hooks lived in an inline script of `admin/base_site.html`; an adapter
  goes in a static file loaded by the `Media` of the admin (or of the widget)
  that uses the editor: it works under a CSP, loads only where the editor is
  and needs no template. See "Rich Text Editors" in the README.
- Baton has no built-in editor adapter any more: the CKEditor one is gone too.
  django-editor-js works out of the box, as it registers its own adapter
  (`editor_js/js/baton_adapter.js`, loaded with its widget). A project on
  django-ckeditor (CKEditor 4) registers one:

  ```js
  const widget = (fieldId) => CKEDITOR.instances[fieldId] ? document.getElementById(fieldId).closest('.django-ckeditor-widget') : null
  Baton.AI.registerEditorAdapter({
    name: 'ckeditor',
    getFields: () => Object.keys(CKEDITOR.instances),
    getValue: (fieldId) => CKEDITOR.instances[fieldId]?.getData(),
    setValue: (fieldId, value) => { if (!CKEDITOR.instances[fieldId]) return false; CKEDITOR.instances[fieldId].setData(value); return true },
    setCorrect: (fieldId, icon) => { const w = widget(fieldId); if (!w) return false; w.after(icon); return true },
    getWidget: widget,
  })
  ```
- The warnings about the models that cannot be used (Baton 5.13) are drawn by
  `admin/base.html`, below the title of the page: a project that added
  `{% baton_ai_warnings %}` to the `messages` block of its
  `admin/base_site.html` removes it, or they show twice.
- `Baton.AI.editorFields` is computed on each read, so editors that start
  after Baton are seen too.
- The AI image input (`BatonAiImageField`) has no inline style or script: the
  subject is a pin (draggable, or placed with a click or the arrow keys) and
  the subject location field it fills is hidden. Its strings are translated by
  Django (`baton/i18n.py`), as the rest of Baton's JS.
