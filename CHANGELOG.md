# Changelog

The notes of each release of django-baton, from 5.14.0. The notes of the releases up to 5.1.2 are on [GitHub](https://github.com/otto-torino/django-baton/releases); from 5.1.3 to 5.13.1 there are none, see the [commit history](https://github.com/otto-torino/django-baton/commits/master).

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
