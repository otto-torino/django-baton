# Changelog

The notes of each release of django-baton, from 5.14.0. The notes of the releases up to 5.1.2 are on [GitHub](https://github.com/otto-torino/django-baton/releases); from 5.1.3 to 5.13.1 there are none, see the [commit history](https://github.com/otto-torino/django-baton/commits/master).

## 6.0.0b11 (2026-12-16)

The eleventh beta: the models of Baton AI come only from the catalog of the Baton service, and there is no default model any more.

```bash
pip install --pre "django-baton==6.0.0b11"
```

### Changes

- **Models from the catalog of the service only**: the models are the ones configured on the Baton service, which Baton asks for (cached, free of credit). The static lists are gone: `baton.ai.AIModels` and `AI["DYNAMIC_MODELS"]` no longer exist, an import of `baton.ai` fails. Write the ids of the catalog, `provider:model`, in the `*_MODEL` settings (or return them from `MODELS`); see [MIGRATION.md](https://github.com/otto-torino/django-baton/blob/6.0.0b11/MIGRATION.md).
- **No default model**: a feature whose `*_MODEL` is not set is off, its buttons are not shown, without a warning. A request without a model is refused before it reaches the service.

## 6.0.0b10 (2026-12-15)

The tenth beta: the button of the AI corrections moves on the right of its field.

```bash
pip install --pre "django-baton==6.0.0b10"
```

### Changes

- **AI corrections**: the button is on the right of the field, or of the whole editor, as the tools at the top of the page (a `b-btn` with the height of the field), no longer a small icon beside the label. The check of a text already correct comes after it; the counter of a textarea and the other AI buttons stay under the field. An editor adapter without `getWidget` keeps the small button beside the label, since its field is hidden.

## 6.0.0b9 (2026-12-10)

The ninth beta: the "Add …" shortcuts of the dashboard leave out the models that the admin index hides.

```bash
pip install --pre "django-baton==6.0.0b9"
```

### Fixes

- The "Add …" shortcuts of the dashboard leave out the models that the admin index hides (`get_model_perms` all `False`, as Django's index reads it): their add form is reached from elsewhere, e.g. a popup or a page of the project, and alone it may be of no use.

## 6.0.0b8 (2026-12-10)

The eighth beta: the warnings of the AI no longer push the dashboard down, and the form of a theme previews the colors of the settings for its empty fields.

```bash
pip install --pre "django-baton==6.0.0b8"
```

### Fixes

- The warnings of the AI on the dashboard and on the other two-column pages span both columns, below the title: they were a cell beside the recent actions, which pushed the content below them, after a tall empty space.
- The form of a theme previews an empty field with the value of `BATON['THEME']`, as the theme will be once saved, and shows it as the placeholder and in the swatch: it showed the colors of Baton instead, and the sidebar lost the color of the settings.

## 6.0.0b7 (2026-12-10)

The seventh beta: a theme sets the color of the boxes and the size of the text; the answer of a yes / no field and the chosen radio stand out, filled with the accent.

```bash
pip install --pre "django-baton==6.0.0b7"
```

### What is new

- A theme sets the color of the boxes (fieldsets, lists, cards), with its dark version: their headers follow it, and without the dark version the dark theme has it darkened, as for the sidebar. `surface` and `surface_dark` in `BatonTheme`, `SURFACE` and `SURFACE_DARK` in `BATON['THEME']`.
- A theme sets the size of the text: `small`, `medium` (the default), `large` or `x-large`, and the whole admin grows or shrinks with it. `font_size` in `BatonTheme`, `FONT_SIZE` in `BATON['THEME']`; the variable `--baton-font-size`.

### Changes

- The answer of a yes / no field and the option of a group of radios stand out: filled with the accent color, white text, as a checked box; they were a white segment on a gray one, hard to tell apart.

## 6.0.0b6 (2026-12-10)

The sixth beta: in the collapsed sidebar a section of the menu is the icon of its title, its voices open in a panel beside it; the icon of a title stands for its voices in the expanded sidebar; a long menu in the collapsed sidebar scrolls, with the button that expands it in sight.

```bash
pip install --pre "django-baton==6.0.0b6"
```

### What is new

- In the collapsed sidebar (the rail of icons) a titled section of the menu is one icon, the one of its title (`icon` in `MENU`, else a folder), and its voices open in a panel beside it, as the pinned and recent pages do: the rail no longer lists every voice of every section. In the expanded sidebar a title with an icon of its own shows it, and its voices show none; a title without one shows none, and its voices keep theirs.

### Fixes

- A long menu in the collapsed sidebar scrolls: it overflowed the window, covering the button that expands the sidebar again, with no way to reach it nor the last voices. The panels beside the rail open next to their icon, in the window, and close when the rail scrolls the icon out of sight.

## 6.0.0b5 (2026-12-10)

The fifth beta: dashboard tabs for some users only, the pinned and recent pages of each user, the title of the admin home in the language of the page, and the rows of a fieldset that Chromium sometimes left undrawn.

```bash
pip install --pre "django-baton==6.0.0b5"
```

### What is new

- A tab of the dashboard can be for some users only: `"perms"` in `BATON['DASHBOARD_TABS']`, a list of permissions (one of them is enough, as in `MENU`), and `"visible"`, a function of the request or its dotted path. A user who may see none of the tabs gets the apps, and a lazy tab is not loaded for a user it is not for (404).

### Fixes

- The pinned and recent pages on top of the sidebar are each user's: they were kept in the browser for whoever logged in, so after logging in with another account the sidebar showed the pages of the previous one. The lists of the betas, one for the whole browser, are dropped once: their pinned pages are to be pinned again.
- The default title of the admin home (`INDEX_TITLE`, "Site administration") comes in the language of the page: it was translated once, at the start, in the language of `LANGUAGE_CODE`.
- The rows of a fieldset are always drawn: Chromium sometimes drew none of the first rows of a fieldset (the fields were in the page, with no box), on a page that loaded slowly with iframes in its fields (Editor.js), when the body of the fieldset was the container of the container queries that put the languages of a field side by side. The fieldset is the container now, the width is the same.

## 6.0.0b4 (2026-12-09)

The fourth beta: the change form tells a project about its unsaved changes, and the package no longer ships the sources of the frontend, which broke `collectstatic` with `ManifestStaticFilesStorage`.

```bash
pip install --pre "django-baton==6.0.0b4"
```

### What is new

- `Baton.changeForm.hasUnsavedChanges()` and `Baton.changeForm.leave(url)`: a link of a project in a change form can ask about the unsaved changes in its own words, in a `Baton.Modal`, and then leave without the warning of the browser too (see the [JavaScript docs](docs/javascript.rst)).

### Fixes

- The package ships only the static files served at runtime (Django's admin files Baton overrides, the images, the compiled bundle in `app/dist`): the sources of the frontend (`app/src`, `package.json`, `vite.config.js`, …) were in it too, so `collectstatic` collected them and failed with `ManifestStaticFilesStorage` on the `@import 'tailwindcss'` of their CSS. A project that left them out of `collectstatic` (an `ignore_patterns` of its own) no longer needs it.
- The list of the object switcher in the breadcrumbs, asked without a valid `lang` while the translations are deactivated, comes in the language of `LANGUAGE_CODE`: it was given `None` (`translation.get_language()`).

## 6.0.0b3 (2026-12-04)

The third beta: a search in the long selects, the color of the sidebar in the theme, templates in the fieldsets (and tabs made of one), more room for the fields in several languages, and the fixes of a second project migrated to Baton 6.

```bash
pip install --pre "django-baton==6.0.0b3"
```

### What is new

- **Long selects get a search:** a select with more than 20 options (`SELECT_SEARCH_THRESHOLD`) opens the panel of the switches of the breadcrumbs: a search field, the options filtered while typing, the chosen one checked, and the panel under the field or above it, always inside the window. The select stays in the form, so Django's scripts (the links of related fields, a new object from their popup) and the project's keep working. Not for the multiple selects, Django's `autocomplete_fields` or a select with `data-baton-native-select`; `0` keeps them all native.
- **The color of the sidebar in the theme:** a sidebar color (and its dark version) in `BatonTheme` and `BATON['THEME']` (`SIDEBAR`, `SIDEBAR_DARK`). Its text, borders, hover and current voice follow it, light on a dark color and dark on a light one; the dark theme without its own color has the same one darkened. Before, a colored sidebar took a dozen variables in the extra CSS.
- **The languages of a field have the room:** a form with the versions of fields in several languages side by side takes the width of the screen (up to 96rem), a field alone keeping its own; when a column would be narrower than 18rem (26rem for a textarea or an editor) the languages of the row all go one under the other, never some beside and some below. Three editors are side by side on a wide screen, one under the other on a laptop, while their titles stay side by side.
- **Templates in the fieldsets, and tabs made of a template:** `baton_fieldset_includes` on the ModelAdmin puts templates of the project at the top or the bottom of a fieldset chosen by one of its classes, with the context of the form; a fieldset without fields shows only them, so a tab can hold a list, a widget or any page of the project. Baton 5 got there by moving with JS an element with a `tab-fs-NAME` class.
- **Textareas:** as wide as the other fields (42rem) instead of their 40 columns, and the user widens them by the corner up to the row, not only makes them taller; the counter below follows.

### Fixes

- A textarea that a widget replaces with its own control (a map, an editor) and hides with the `hidden` attribute or a class has no counter of words under it: only an inline `display: none` was seen, and the counter of an invisible field showed over the next label.
- The summary of a collapsed row of an inline reads a value of JSON (the coordinates of a map widget): a list by how many elements it has, an object by its plain values with the numbers rounded, instead of the raw JSON; a color (#rrggbb) is a dot of that color, and the parts of the summary are apart by a space instead of a dot.
- The breadcrumbs of a template written for Django before 5.1 (a `<div>` of links separated by `&rsaquo;`) become the list Django renders now: the last crumb was glued to its separator, and the switches did not find their crumb.
- The cells of a list that Django marks `nowrap` (dates, times, foreign keys) stay on one line, as in Django: a date went on two or three.
- `--baton-sidebar-active-fg` colors the current voice of the sidebar (it was declared, never used).
- The fields of one line of a change form all take the row up to the same width: a select took the whole row, a text field of the project (a plain `TextInput`) stayed at its 20 characters.
- A change form opened on a tab by the hash of its address (`#fs-flags`, after a "save and continue") stays at the top: the browser scrolled to the panel of the tab, which has that id, and the title and the tabs were above the window.
- A tabular inline wider than the window scrolls sideways in its box, as it was meant to: the fieldset around it grew as wide as the table (the default of a fieldset), and the hidden label of the column of the actions, placed against the page, made the whole page scroll.
- The icon of the help beside the header of a column of a tabular inline stays on the line of the label, with the asterisk of a required field: both went each on a line of their own.
- A popover taller than the room above and below its button (the switches of the breadcrumbs) is shortened, with its list scrolling, instead of covering the button.

## 6.0.0b2 (2026-12-04)

The second beta: the fixes found migrating a real project (from Baton 4) to Baton 6, and a migration guide to follow in order.

```bash
pip install --pre "django-baton==6.0.0b2"
```

### Fixes

- A view of the project that extends `admin/change_list.html` without a `ChangeList` (a page of its own, with its title) no longer fails on the counter of the title.
- `{% baton_theme %}`, left in the `admin/base_site.html` of a Baton 4 or 5 project, no longer prints its values at the top of every page.
- A list without results that a third-party script fills with a table of its own (django-cabinet, with its folders) no longer shows the empty state above it.
- A view of the project that extends `admin/change_list.html` and replaces its content, without a `ChangeList`, no longer gets the object tools of a list (they were in that content in Django's template).
- The Font Awesome classes of Baton 4 menus (`fa fa-user`, `fa-solid fa-gear`) are mapped onto Lucide icons, as the Material names of Baton 5 already were.

### Docs

- [MIGRATION.md](MIGRATION.md) starts with the steps of a migration, in order, then a table of the settings and one from Bootstrap to Baton's classes; it covers a migration from Baton 4 too.

## 6.0.0b1 (2026-12-04)

The first beta of Baton 6, a rewrite of the admin UI. Try it on a staging copy of your project and tell us what breaks: the stable 6.0 follows once the beta has had some use.

```bash
pip install --pre "django-baton==6.0.0b1"
```

**Requirements:** Django 6.1 or later, Python 3.12 or later. On an older Django, stay on Baton 5 and pin it: `django-baton<6` (otherwise an upgrade of Baton would upgrade Django too). Baton 5 keeps getting fixes.

**Before upgrading, read [MIGRATION.md](MIGRATION.md)**: it lists every change a project may have to act on (templates, settings, CSS variables, JS API). Then run `python manage.py migrate` (Baton 6 adds three migrations: the structured themes and the history).

### What is new

- **A new design**, light and dark, drawn by the server: Baton now overrides Django's admin templates, styled with Tailwind, instead of rewriting the page with JavaScript after it loads. No more flash on load, no Bootstrap, no jQuery in Baton's code, no requests to Google (icons and fonts are local).
- **Command palette** (Ctrl+K / Cmd+K): go to any page, add an object, reopen the ones you changed lately, switch theme; your `SEARCH_FIELD` results show here. `?` lists the keyboard shortcuts.
- **Header and sidebar:** breadcrumbs in the header, with a switch between the models of an app and between the objects of a model; pinned and recent pages in the sidebar; the sidebar collapses to a rail of icons.
- **Changelist:** the filters in a drawer, the active filters as chips, a bar for the bulk actions, sortable rows, the header of the columns in sight while the list scrolls.
- **Change form:** fieldsets as boxes, the tabs rendered by the server (same classes as Baton 5), translated fields side by side (django-modeltranslation), a sticky save bar with unsaved changes and Ctrl+S / Cmd+S, the fields with an error listed as links after a failed save.
- **Dashboard:** a greeting, "Add …" for the models you added objects to lately, the apps as boxes, the recent actions; your own widgets above the apps with a `baton/dashboard.html` template. `{% baton_ai_stats %}` is now drawn by the server, without chart.js: the cost of each day stacked by feature, on a scale, with the details of the day on hover.
- **Dashboard tabs** (`DASHBOARD_TABS`, as in 5.15): the tabs are the project's, with its labels, icons and templates, the apps in one of them if it wants; a lazy tab loads when it opens. Baton has no tab of its own. The fixed Analytics and AI tabs of 5.14 (`ANALYTICS`, `AI['DASHBOARD_TEMPLATES']`) are gone.
- **Themes:** `BatonTheme` and `BATON['THEME']` are structured (colors for light and dark, radius, density, font, extra CSS) with a live preview. Themes written for Baton 5 are deactivated by the migration: rewrite them with the new fields.
- **History** (superusers): every action of every user in the admin, filterable, linked from each list and app.
- **Baton AI:** the same features and Python API, on the new dialogs and toasts; rich text editors take part through editor adapters (django-editor-js brings its own). The models come from the catalog of the service by default (`AI['DYNAMIC_MODELS']`, opt-in in Baton 5.13; `False` keeps the static lists of `AIModels`): a model that cannot be used stays chosen, with a warning, and only its feature is off.
- **Accessibility and languages:** AA contrast in both themes, ARIA on tabs, menus and dialogs, right-to-left layouts; Italian, Spanish and Persian.
- **Toasts** as in 5.14.1: at the bottom right, above the save bar of a change form; success, info and debug go away after 5 seconds, warnings and errors stay until closed. `Baton.translations` still takes the strings by language, as in Baton 5.

### Gone

`CHANGELIST_FILTERS_IN_MODAL`, `CHANGELIST_FILTERS_ALWAYS_OPEN`, `CHANGELIST_FILTERS_FORM`, `MENU_TITLE`, `COLLAPSABLE_USER_AREA`, `GRAVATAR_*`, `Baton.jQuery`, `window.bootstrap`, the `--bs-baton-*` CSS variables, the Material Symbols icons, the built-in CKEditor adapter and the legacy editor hooks. MIGRATION.md says what replaces each.

## 5.16.0 (2026-12-16)

The models of Baton AI come only from the catalog of the Baton service, and there is no default model any more. Read **Removed** below before upgrading: a project that imports `baton.ai.AIModels` no longer starts.

### Changes

- **Models from the catalog of the service only**: the models are the ones configured on the Baton service, which Baton asks for (`GET /api/v1/models/`, cached, free of credit). The `*_MODEL` settings, or the `MODELS` function, give ids of the catalog, `provider:model`, or a code that works when one provider alone has it.
- **No default model**: a feature whose `*_MODEL` is not set is off, its buttons are not shown. Baton used `gpt-4o-mini`, or `gpt-image-1.5` for the images: the provider shut `gpt-image-1.5` down on 2026-12-01 and shuts `gpt-4o` and `gpt-4o-mini` down on 2027-01-14. Set the model of every feature you use.
- A request without a model is refused before it reaches the service.

### Removed

- `baton.ai.AIModels` and its static lists, and `AI["DYNAMIC_MODELS"]` (now ignored): write the ids of the catalog in the `*_MODEL` settings instead of the constants of `AIModels`.

## 5.15.1 (2026-12-15)

### Changes

- **AI corrections**: the button is on the right of the field, or of the whole editor, styled as the object tools (`btn btn-primary`, the `spellcheck` icon, "Correct the text" as its tooltip), no longer an icon in the label. The green check of a text already correct comes after the button, once. An editor adapter without `getWidget` keeps the button in the label, since its field is hidden.
- The default `CORRECTION_SELECTORS` leave out the time of the date-time fields (`.vTimeField`), as they did the date.

### Fixes

- The correction button of a row added to an inline corrects its field: Django clones the row from the empty form, handlers included, and the button corrected the empty field of the template, so nothing happened.
- The default title of the admin home (`INDEX_TITLE`, "Site administration") comes in the language of the page: it was translated once, at the start, in the language of `LANGUAGE_CODE`.

## 5.15.0 (2026-12-03)

The tabs of the admin home are now the project's. If you configured the Analytics or AI tab of 5.14, read **Removed** below before upgrading.

### What is new

- **Dashboard tabs** (`BATON['DASHBOARD_TABS']`): the project declares the tabs of the admin home, in its order, each with its `label` and its content: a `template` of the project, rendered with the context of the page and the variables of its `context`, or the apps (`"apps": True`). Baton has no tab of its own. The setting is the same as in Baton 6: `icon` and `lazy`, options of Baton 6, are ignored.

  ```python
  BATON = {
      "DASHBOARD_TABS": [
          {"label": "AI", "template": "myapp/admin/ai_status.html"},  # {% baton_ai_stats %} and more
          {"label": "Applications", "apps": True},
      ],
  }
  ```

### Removed

- `BATON['ANALYTICS']` and `BATON['AI']['DASHBOARD_TEMPLATES']`, with the fixed Analytics and AI tabs of 5.14: they are ignored. Declare the tabs in `DASHBOARD_TABS` instead, with templates of your own (the frame of your analytics dashboard in one, `{% baton_ai_stats %}` and your templates in another).

## 5.14.1 (2026-12-03)

### Changes

- **Toasts** (`MESSAGES_TOASTS` and `Baton.notify`) show at the bottom right, above the fixed submit row of the change form, no longer over the user menu and the object tools. Success, info and debug toasts go away after 5 seconds, not while the pointer or the focus is on them; warning and error toasts still stay until dismissed.

## 5.14.0 (2026-12-02)

The Analytics and AI tabs on the admin home, and bug fixes for Baton 5. Upgrading is recommended, especially if you use `SEARCH_FIELD`.

### What is new

- **Dashboard tabs:** configured, they take the place of the apps on the admin home, for all the staff; one alone shows without the bar of the tabs, none leaves the home as it was. A project with its own `admin/index.html` keeps it until it removes it.
  - **Analytics:** a shared analytics dashboard embedded from its link, `BATON['ANALYTICS']` (keep the link in the environment), in the theme of the admin. With a Content Security Policy, allow its host in `frame-src` and `script-src`.
  - **AI:** the stats of Baton AI, when its credentials are set, and the templates of the project in `BATON['AI']['DASHBOARD_TEMPLATES']`.
- The stats of Baton AI wait for the service up to `AI['STATS_TIMEOUT']` seconds (5): a slow service no longer blocks the admin home.

### Fixes

- **Security:** the results of `SEARCH_FIELD`, the icons of the menu voices and the username in the sidebar are inserted as text, no longer as HTML. A label containing markup could run script in the admin.
- The search field of the sidebar no longer breaks when `SEARCH_FIELD` has no `label`: the placeholder is the translated "Search".
- With custom `Baton.translations`, the keys you did not override fall back to Baton's own strings instead of showing nothing.
- The theme toggle of the user menu updates Django's `data-theme` too, so Django's widgets follow it.
- With `CHANGELIST_FILTERS_FORM`, the date range filters (django-admin-rangefilter) no longer submit on their own.
- The hover color of the nav links in `root.css` is a valid CSS color (it was a Sass function, ignored by browsers).
- Valid markup for the include / exclude links of the multiple choice filter.
- The fixed submit row of the change form is aligned with the content between the lg and xl breakpoints, no longer under the menu.
- No debug logs in the browser console from the AI vision fields; errors are logged with `console.error`.
