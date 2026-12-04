/**
 * The fields of a BatonTheme: the page previews their values while they change,
 * through the same variables and attributes as baton/theme.html (set with the
 * CSSOM, which a Content Security Policy allows). In the dark theme the colors
 * are the dark ones when given, else the light ones (the sidebar: theme.css
 * darkens it, as on the other pages). The color fields get a picker beside them.
 */
import { controller } from '../core/controllers'

// as RADIUS in baton/theme.py
const RADIUS = { none: '0', small: '0.25rem', medium: '0.375rem', large: '0.75rem' }
const HEX6 = /^#[0-9a-f]{6}$/i
const COLORS = ['primary', 'accent']
const COLOR_FIELDS = /^(primary|accent|sidebar)(_dark)?$/

const root = document.documentElement
// the values of the fields of the form, by name
const values = {}

function previewColors () {
  const dark = root.dataset.theme === 'dark'
  for (const name of COLORS) {
    const light = values[name] || ''
    const value = dark && values[`${name}_dark`] ? values[`${name}_dark`] : light
    const valid = light && CSS.supports('color', light) && CSS.supports('color', value)
    if (valid) root.style.setProperty(`--baton-theme-${name}`, value)
    else root.style.removeProperty(`--baton-theme-${name}`)
    // valid: the shades follow (theme.css); empty: the colors of Baton
    if (valid) root.setAttribute(`data-baton-${name}`, '')
    else if (!light) root.removeAttribute(`data-baton-${name}`)
  }
  previewSidebar()
}

// as on the page: both colors as variables, theme.css picks the one of the theme
function previewSidebar () {
  const light = values.sidebar || ''
  const dark = values.sidebar_dark || ''
  if (!light) {
    root.removeAttribute('data-baton-sidebar')
    root.style.removeProperty('--baton-theme-sidebar')
    root.style.removeProperty('--baton-theme-sidebar-dark')
    return
  }
  // an invalid value while typing: the last valid one stays
  if (CSS.supports('color', light)) {
    root.style.setProperty('--baton-theme-sidebar', light)
    root.setAttribute('data-baton-sidebar', '')
  }
  if (!dark) root.style.removeProperty('--baton-theme-sidebar-dark')
  else if (CSS.supports('color', dark)) root.style.setProperty('--baton-theme-sidebar-dark', dark)
}

function preview (name, value) {
  values[name] = value
  const style = root.style
  if (name === 'radius') {
    if (RADIUS[value]) style.setProperty('--baton-radius', RADIUS[value])
    else style.removeProperty('--baton-radius')
  } else if (name === 'density') {
    if (value === 'compact') root.setAttribute('data-density', 'compact')
    else root.removeAttribute('data-density')
  } else if (name === 'font') {
    if (value) style.setProperty('--baton-font-sans', value)
    else style.removeProperty('--baton-font-sans')
  } else if (name === 'css') {
    // the extra CSS, in its <style> of the page (baton/theme.html, with its nonce)
    const extra = document.getElementById('baton-theme-extra')
    if (extra) extra.textContent = value
  } else {
    previewColors()
  }
}

// the user switches between light and dark: the colors of the other theme
let watching = false
function watchTheme () {
  if (watching) return
  watching = true
  new MutationObserver(previewColors).observe(root, { attributes: true, attributeFilter: ['data-theme'] })
}

controller('theme-field', (field) => {
  const name = field.dataset.batonThemeField
  const update = () => preview(name, field.value.trim())
  field.addEventListener('input', update)
  field.addEventListener('change', update)
  // the page shows the theme being edited from the start, not the active one
  update()
  watchTheme()

  if (!COLOR_FIELDS.test(name)) return
  const picker = document.createElement('input')
  picker.type = 'color'
  picker.className = 'baton-color-picker'
  picker.tabIndex = -1
  picker.setAttribute('aria-hidden', 'true')
  // an empty field shows the color it falls back to, its placeholder, not black
  const sync = () => {
    const value = field.value.trim() || field.placeholder.trim()
    if (HEX6.test(value)) picker.value = value
  }
  sync()
  field.addEventListener('input', sync)
  picker.addEventListener('input', () => {
    field.value = picker.value
    field.dispatchEvent(new Event('input', { bubbles: true }))
  })
  // one control: the text and the swatch side by side, joined
  const group = document.createElement('span')
  group.className = 'baton-color-field'
  field.before(group)
  group.append(field, picker)
})
