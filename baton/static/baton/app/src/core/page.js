/**
 * The kind of admin page being displayed.
 *
 * Read from the body classes Django's templates set (dashboard, change-list,
 * change-form, login…), with the url as a fallback for the pages that have none.
 * A project can override it with Baton.detectPageHook(defaultFn).
 */
const ADMIN = String.raw`^(\/[a-z]{2}(?:-[a-z]+)?)?\/admin\/`

function matches (suffix) {
  return new RegExp(ADMIN + suffix).test(location.pathname)
}

export default function detectPage () {
  const body = document.body.classList

  if (body.contains('dashboard')) return 'dashboard'
  if (body.contains('login') || matches(String.raw`login\/$`)) return 'login'
  if (matches(String.raw`logout\/$`)) return 'logout'
  if (matches(String.raw`password_change\/done\/$`)) return 'password_change_success'
  if (matches(String.raw`password_change\/$`)) return 'password_change'
  if (matches(String.raw`doc\/`)) return 'admindocs'
  if (body.contains('change-form') || document.getElementById('content-main')?.querySelector('form[id$="_form"]')) {
    return /\/add\/$/.test(location.pathname) ? 'add_form' : 'change_form'
  }
  if (body.contains('change-list') || document.getElementById('changelist')) return 'changelist'
  if (body.contains('delete-confirmation')) return 'delete_confirmation'
  if (document.getElementById('change-history') || /\/history\/$/.test(location.pathname)) return 'changehistory'
  if (body.contains('app-index')) return 'app_index'
  return 'default'
}
