/**
 * Translations for the strings built in JS.
 *
 * The catalog comes from the server (json_script#baton-i18n, see
 * baton/i18n.py), translated by Django with the rest of the admin, so the
 * strings live in one place: the .po files. A project can still override any
 * of them with Baton.translations = { key: 'text' }, or by language as in
 * Baton 5: { it: { key: 'testo' }, en: { … } } (the language of the page, then
 * its base language: it for it-ch).
 */
let catalog = null

// the keys of Baton 5 that Baton 6 calls otherwise
const RENAMED = {
  lightTheme: 'themeLight',
  darkTheme: 'themeDark',
  collapseMenu: 'collapseSidebar',
  expandMenu: 'expandSidebar',
}

function overrides () {
  const custom = window.Baton?.translations
  if (!custom || typeof custom !== 'object') return {}
  const language = (document.documentElement.lang || '').toLowerCase()
  const byLanguage = [language, language.split('-')[0]]
    .map((code) => custom[code])
    .find((value) => value && typeof value === 'object')
  const merged = { ...custom, ...(byLanguage || {}) }
  for (const [old, current] of Object.entries(RENAMED)) {
    if (typeof merged[old] === 'string' && typeof merged[current] !== 'string') merged[current] = merged[old]
  }
  return merged
}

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
  const custom = overrides()
  let message = typeof custom[key] === 'string' ? custom[key] : load()[key]
  if (typeof message !== 'string') return key
  if (params) {
    message = message.replace(/%\((\w+)\)s/g, (match, name) => (name in params ? String(params[name]) : match))
  }
  return message
}

export default t
