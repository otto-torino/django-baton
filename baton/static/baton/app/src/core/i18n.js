/**
 * Translations for the strings built in JS.
 *
 * The catalog comes from the server (json_script#baton-i18n, see
 * baton/i18n.py), translated by Django with the rest of the admin, so the
 * strings live in one place: the .po files. A project can still override any
 * of them with Baton.translations = { key: 'text' }.
 */
let catalog = null

function load () {
  if (catalog) return catalog
  try {
    catalog = JSON.parse(document.getElementById('baton-i18n')?.textContent || '{}')
  } catch {
    catalog = {}
  }
  return catalog
}

export function t (key, params) {
  const custom = window.Baton?.translations
  let message = custom && typeof custom[key] === 'string' ? custom[key] : load()[key]
  if (typeof message !== 'string') return key
  if (params) {
    message = message.replace(/%\((\w+)\)s/g, (match, name) => (name in params ? String(params[name]) : match))
  }
  return message
}

export default t
