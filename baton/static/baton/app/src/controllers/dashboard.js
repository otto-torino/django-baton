/**
 * The tabs of the dashboard (baton/dashboard_tabs.html): the Analytics one
 * shows a shared dashboard of Plausible in the theme of the admin, the AI one
 * is loaded when it opens, so the admin home does not wait for Baton AI.
 */
import { controller, mount } from '../core/controllers'
import Dispatcher from '../core/dispatcher'
import { $$ } from '../core/dom'
import { pinnedPages } from './personal'

// the pinned pages shown among the shortcuts of the dashboard, at most
const PINNED_SHORTCUTS = 8

// the iframe follows the theme of the admin: Plausible takes it in the address
function plausible (iframe) {
  iframe.style.height = `${iframe.dataset.batonHeight}px`
  const update = () => {
    const url = new URL(iframe.dataset.batonPlausible, window.location.href)
    url.searchParams.set('theme', document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light')
    if (iframe.src !== url.href) iframe.src = url.href
  }
  update()
  document.addEventListener('baton:theme', update)
}

async function load (box) {
  if (box.dataset.batonLoaded) return
  box.dataset.batonLoaded = 'true'
  try {
    const response = await fetch(box.dataset.batonSrc, {
      credentials: 'same-origin',
      headers: { 'X-Requested-With': 'XMLHttpRequest' },
    })
    // a session expired leads to the login page
    if (!response.ok || response.redirected) throw new Error(`HTTP ${response.status}`)
    box.innerHTML = await response.text()
    mount(box)
  } catch (error) {
    console.error('Baton: the tab of the dashboard could not be loaded', error)
    const message = document.createElement('p')
    message.className = 'm-0 text-sm text-danger'
    message.textContent = box.dataset.batonError
    box.replaceChildren(message)
  } finally {
    box.removeAttribute('aria-busy')
  }
}

controller('dashboard', (container) => {
  $$('iframe[data-baton-plausible]', container).forEach(plausible)
  const boxes = $$('[data-baton-src]', container)
  // the tab open on load (the first one, the one in the address, or the only one)
  boxes.filter((box) => !box.closest('[role="tabpanel"]')?.hidden).forEach(load)
  Dispatcher.register('onTabChanged', ({ panel }) => {
    boxes.filter((box) => panel?.contains(box)).forEach(load)
  })
})

// The shortcuts above the dashboard: the pinned pages first (the browser keeps
// them, so they are drawn here), then the "Add …" of the server. The bar shows
// only when it has some; it follows the pins of the other tabs.
controller('dashboard-shortcuts', (bar) => {
  const render = () => {
    for (const chip of $$('.baton-pinned-chip', bar)) chip.remove()
    const chips = pinnedPages().slice(0, PINNED_SHORTCUTS).map((page) => {
      const link = document.createElement('a')
      link.className = 'b-chip baton-pinned-chip'
      link.href = page.url
      if (page.detail) link.title = `${page.label} · ${page.detail}`
      link.innerHTML = page.icon
      link.append(page.label)
      return link
    })
    bar.prepend(...chips)
    bar.hidden = !bar.children.length
  }
  render()
  document.addEventListener('baton:pinned', render)
  window.addEventListener('storage', (event) => { if (event.key === 'baton-pinned') render() })
})
