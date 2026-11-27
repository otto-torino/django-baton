/**
 * Light / dark / system theme.
 *
 * localStorage['baton-theme'] holds the preference (light, dark or auto);
 * html[data-theme] holds the resolved theme. The inline script in
 * admin/base.html applies it before the first paint, this module keeps it in
 * sync afterwards (preference changes, system changes in auto mode).
 */
const KEY = 'baton-theme'
const PREFERENCES = ['light', 'dark', 'auto']
const system = window.matchMedia('(prefers-color-scheme: dark)')

let forced = null

function read () {
  try {
    const value = localStorage.getItem(KEY)
    return PREFERENCES.includes(value) ? value : 'auto'
  } catch {
    return 'auto'
  }
}

export function getPreference () {
  return forced || read()
}

export function resolve (preference = getPreference()) {
  if (preference === 'auto') return system.matches ? 'dark' : 'light'
  return preference
}

function apply () {
  const root = document.documentElement
  root.dataset.theme = resolve()
  root.dataset.themePreference = getPreference()
  document.dispatchEvent(new CustomEvent('baton:theme', { detail: { theme: root.dataset.theme } }))
}

export function setPreference (preference) {
  if (forced || !PREFERENCES.includes(preference)) return
  try {
    localStorage.setItem(KEY, preference)
  } catch {
    // storage unavailable: the choice lasts for this page only
  }
  apply()
}

export function init (config) {
  forced = PREFERENCES.includes(config.forceTheme) ? config.forceTheme : null
  system.addEventListener('change', () => {
    if (getPreference() === 'auto') apply()
  })
  apply()
}

export default { init, getPreference, setPreference, resolve }
