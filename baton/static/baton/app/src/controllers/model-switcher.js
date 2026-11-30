/**
 * The switch between the models of an app (baton/model_switcher.html), as
 * GitHub's between repositories: its button goes beside the model in the
 * breadcrumbs; the panel filters the models while typing and moves with the
 * arrows.
 */
import { controller } from '../core/controllers'
import { $, $$ } from '../core/dom'

// the crumb of the model: its link (a change form, a history…), or the
// current crumb when it is the list itself
function crumbOf (url, label) {
  const crumbs = $$('#header ol.breadcrumbs li')
  const link = crumbs.find((crumb) => crumb.querySelector(`a[href="${CSS.escape(url)}"], a[href^="${CSS.escape(url)}?"]`))
  if (link) return link
  const last = crumbs.at(-1)
  return last && last.textContent.trim() === label ? last : null
}

const normalize = (text) => text.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase()

/**
 * Puts the button beside the crumb of the model. Called by an inline script
 * right after the header (baton/model_switcher.html), before it is painted, so
 * that the breadcrumbs do not widen once the page has loaded; then by the
 * controller. False when the page has no crumb of the model: no switch.
 */
export function placeModelSwitcher (panel = document.getElementById('baton-model-switcher')) {
  const trigger = panel && document.querySelector(`[popovertarget="${panel.id}"]`)
  if (!trigger) return false
  if (!trigger.hidden) return true
  const crumb = crumbOf(panel.dataset.batonModelUrl, panel.dataset.batonModelLabel)
  if (!crumb) return false
  crumb.append(trigger)
  trigger.hidden = false
  trigger.setAttribute('aria-expanded', 'false')
  return true
}

controller('model-switcher', (panel) => {
  if (!placeModelSwitcher(panel)) return
  const trigger = document.querySelector(`[popovertarget="${panel.id}"]`)

  const search = $('[data-baton-model-switcher-search]', panel)
  const items = $$('[data-baton-model-switcher-item]', panel)
  const empty = $('[data-baton-model-switcher-empty]', panel)
  const visible = () => items.filter((item) => !item.parentElement.hidden)

  const filter = () => {
    const query = normalize(search.value.trim())
    for (const item of items) item.parentElement.hidden = Boolean(query) && !normalize(item.textContent).includes(query)
    empty.hidden = visible().length > 0
  }

  panel.addEventListener('toggle', (event) => {
    trigger.setAttribute('aria-expanded', String(event.newState === 'open'))
    if (event.newState !== 'open') return
    search.value = ''
    filter()
    search.focus()
  })
  search.addEventListener('input', filter)

  panel.addEventListener('keydown', (event) => {
    const shown = visible()
    if (!shown.length) return
    const index = shown.indexOf(document.activeElement)
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault()
      const step = event.key === 'ArrowDown' ? 1 : -1
      const next = index === -1 ? (step === 1 ? 0 : shown.length - 1) : (index + step + shown.length) % shown.length
      shown[next].focus()
    } else if (event.key === 'Enter' && event.target === search) {
      event.preventDefault()
      shown[0].click()
    }
  })
})
