/**
 * The fields of a BatonTheme: the page previews their values while they change,
 * through the same variables and attributes as baton/theme.html (set with the
 * CSSOM, which a Content Security Policy allows). The color fields get a
 * picker beside them.
 */
import { controller } from '../core/controllers'

// as RADIUS in baton/theme.py
const RADIUS = { none: '0', small: '0.25rem', medium: '0.375rem', large: '0.75rem' }
const HEX6 = /^#[0-9a-f]{6}$/i

const root = document.documentElement

function preview (name, value) {
  const style = root.style
  if (name === 'primary' || name === 'accent') {
    const valid = value && CSS.supports('color', value)
    if (valid) style.setProperty(`--baton-theme-${name}`, value)
    else style.removeProperty(`--baton-theme-${name}`)
    // valid: the shades follow (theme.css); empty: the colors of Baton
    if (valid) root.setAttribute(`data-baton-${name}`, '')
    else if (!value) root.removeAttribute(`data-baton-${name}`)
  } else if (name === 'radius') {
    if (RADIUS[value]) style.setProperty('--baton-radius', RADIUS[value])
    else style.removeProperty('--baton-radius')
  } else if (name === 'density') {
    if (value === 'compact') root.setAttribute('data-density', 'compact')
    else root.removeAttribute('data-density')
  } else if (name === 'font') {
    if (value) style.setProperty('--baton-font-sans', value)
    else style.removeProperty('--baton-font-sans')
  }
}

controller('theme-field', (field) => {
  const name = field.dataset.batonThemeField
  const update = () => preview(name, field.value.trim())
  field.addEventListener('input', update)
  field.addEventListener('change', update)
  // the page shows the theme being edited from the start, not the active one
  update()

  if (name !== 'primary' && name !== 'accent') return
  const picker = document.createElement('input')
  picker.type = 'color'
  picker.className = 'baton-color-picker'
  picker.tabIndex = -1
  picker.setAttribute('aria-hidden', 'true')
  const sync = () => {
    if (HEX6.test(field.value.trim())) picker.value = field.value.trim()
  }
  sync()
  field.addEventListener('input', sync)
  picker.addEventListener('input', () => {
    field.value = picker.value
    field.dispatchEvent(new Event('input', { bubbles: true }))
  })
  field.after(picker)
})
