# Changelog

The notes of each release of django-baton. The releases before 5.13.2 are on [GitHub](https://github.com/otto-torino/django-baton/releases).

## 5.13.2 (2026-12-02)

Bug fixes for Baton 5. Upgrading is recommended, especially if you use `SEARCH_FIELD`.

- **Security:** the results of `SEARCH_FIELD`, the icons of the menu voices and the username in the sidebar are inserted as text, no longer as HTML. A label containing markup could run script in the admin.
- The search field of the sidebar no longer breaks when `SEARCH_FIELD` has no `label`: the placeholder is the translated "Search".
- With custom `Baton.translations`, the keys you did not override fall back to Baton's own strings instead of showing nothing.
- The theme toggle of the user menu updates Django's `data-theme` too, so Django's widgets follow it.
- With `CHANGELIST_FILTERS_FORM`, the date range filters (django-admin-rangefilter) no longer submit on their own.
- The hover color of the nav links in `root.css` is a valid CSS color (it was a Sass function, ignored by browsers).
- Valid markup for the include / exclude links of the multiple choice filter.
- The fixed submit row of the change form is aligned with the content between the lg and xl breakpoints, no longer under the menu.
- No debug logs in the browser console from the AI vision fields; errors are logged with `console.error`.
