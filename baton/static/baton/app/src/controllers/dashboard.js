/**
 * The tabs of the dashboard (baton/dashboard_tabs.html): a lazy tab is loaded
 * when it opens, so the admin home does not wait for it.
 */
import { controller, mount } from '../core/controllers'
import Dispatcher from '../core/dispatcher'
import { $$ } from '../core/dom'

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
  const boxes = $$('[data-baton-src]', container)
  // the tab open on load (the first one, the one in the address, or the only one)
  boxes.filter((box) => !box.closest('[role="tabpanel"]')?.hidden).forEach(load)
  Dispatcher.register('onTabChanged', ({ panel }) => {
    boxes.filter((box) => panel?.contains(box)).forEach(load)
  })
})

