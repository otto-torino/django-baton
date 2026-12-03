/**
 * The tabs of the dashboard (baton/dashboard_tabs.html): the Analytics one
 * shows a shared dashboard of Plausible in the theme of the admin, the AI one
 * is loaded when it opens, so the admin home does not wait for Baton AI.
 */
import { controller, mount } from '../core/controllers'
import Dispatcher from '../core/dispatcher'
import { $$ } from '../core/dom'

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

