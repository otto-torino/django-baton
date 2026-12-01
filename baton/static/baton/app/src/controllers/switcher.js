/**
 * The switches in the breadcrumbs, as GitHub's between repositories: between
 * the models of an app (baton/model_switcher.html) and between the objects of
 * a model, on its change form (baton/object_switcher.html). The button goes
 * beside its crumb; the panel filters while typing (the objects: on the server,
 * when the model has search fields) and moves with the arrows.
 */
import { controller } from '../core/controllers'
import { $, $$, debounce } from '../core/dom'
import { icon } from '../core/icons'

// the crumb of the switch: the last one (the object), or the one of the model,
// by its link (a change form, a history…) or as the current crumb (the list)
function crumbOf (panel) {
  const crumbs = $$('#header ol.breadcrumbs li')
  if (panel.dataset.batonCrumb === 'last') return crumbs.length > 1 ? crumbs.at(-1) : null
  const { batonUrl: url, batonLabel: label } = panel.dataset
  const link = crumbs.find((crumb) => crumb.querySelector(`a[href="${CSS.escape(url)}"], a[href^="${CSS.escape(url)}?"]`))
  if (link) return link
  const last = crumbs.at(-1)
  return last && last.textContent.trim() === label ? last : null
}

const normalize = (text) => text.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase()

/**
 * Puts the button of a switch beside its crumb. Called by an inline script
 * right after the header, before it is painted, so that the breadcrumbs do not
 * widen once the page has loaded; then by the controller. False when the page
 * has no such crumb: no switch.
 */
export function placeSwitcher (panel) {
  const trigger = panel && document.querySelector(`[popovertarget="${panel.id}"]`)
  if (!trigger) return false
  if (!trigger.hidden) return true
  const crumb = crumbOf(panel)
  if (!crumb) return false
  crumb.append(trigger)
  trigger.hidden = false
  trigger.setAttribute('aria-expanded', 'false')
  return true
}

export function placeSwitchers () {
  for (const panel of $$('[data-baton-switcher]')) placeSwitcher(panel)
}

// an object found by the search, as the ones written by the server
function choice ({ url, label }, currentUrl) {
  const item = document.createElement('li')
  const link = document.createElement('a')
  link.className = 'b-menu-item'
  link.href = url
  link.dataset.batonSwitcherItem = ''
  const current = url === currentUrl
  if (current) link.setAttribute('aria-current', 'page')
  link.innerHTML = `${current ? icon('check', 'size-4 shrink-0') : '<span class="size-4 shrink-0"></span>'}<span class="truncate"></span>`
  link.lastChild.textContent = label
  item.append(link)
  return item
}

controller('switcher', (panel) => {
  if (!placeSwitcher(panel)) return
  const trigger = document.querySelector(`[popovertarget="${panel.id}"]`)

  const search = $('[data-baton-switcher-search]', panel)
  const list = $('[data-baton-switcher-list]', panel)
  const empty = $('[data-baton-switcher-empty]', panel)
  // the choices written by the server, back when the search is emptied
  const initial = [...list.children]
  const items = () => $$('[data-baton-switcher-item]', panel)
  const visible = () => items().filter((item) => !item.parentElement.hidden)
  const { batonSearchUrl: searchUrl, batonCurrentUrl: currentUrl } = panel.dataset

  // the objects matching the search, from the server (the last answer wins)
  let asked = 0
  const remote = debounce(async (query) => {
    const id = ++asked
    try {
      const response = await fetch(`${searchUrl}&q=${encodeURIComponent(query)}`, {
        credentials: 'same-origin',
        headers: { 'X-Requested-With': 'XMLHttpRequest' },
      })
      const data = await response.json()
      if (id !== asked || search.value.trim() !== query) return
      list.replaceChildren(...(data.items || []).map((item) => choice(item, currentUrl)))
      empty.hidden = list.children.length > 0
    } catch {
      // offline, or the session is over: the list stays as it was
    }
  }, 200)

  const filter = () => {
    const raw = search.value.trim()
    if (searchUrl && raw) {
      remote(raw)
      return
    }
    if (searchUrl) {
      asked++
      list.replaceChildren(...initial)
    }
    const query = normalize(raw)
    for (const item of items()) item.parentElement.hidden = Boolean(query) && !normalize(item.textContent).includes(query)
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
