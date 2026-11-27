/**
 * The change form: tabs, the save bar (unsaved changes, ⌘S), the first error.
 */
import { controller } from '../core/controllers'
import Dispatcher from '../core/dispatcher'
import { $, $$ } from '../core/dom'

// Tabs (Primer UnderlineNav, ARIA tabs): the hash keeps the tab across a
// "save and continue"; a tab with errors opens first.
controller('tabs', (container) => {
  const tabs = $$('[role="tab"]', container).filter((tab) => tab.closest('.baton-tabs') === container)
  const panelOf = (tab) => document.getElementById(tab.getAttribute('aria-controls'))

  const select = (tab, { focus = false, updateHash = true } = {}) => {
    for (const other of tabs) {
      const selected = other === tab
      other.setAttribute('aria-selected', String(selected))
      other.tabIndex = selected ? 0 : -1
      const panel = panelOf(other)
      if (panel) panel.hidden = !selected
    }
    if (focus) tab.focus()
    if (updateHash) history.replaceState(history.state, '', `#${tab.dataset.batonTab}`)
    Dispatcher.emit('onTabChanged', { tabId: tab.dataset.batonTab, panel: panelOf(tab) })
  }

  tabs.forEach((tab, index) => {
    tab.addEventListener('click', () => select(tab))
    tab.addEventListener('keydown', (event) => {
      const moves = { ArrowRight: 1, ArrowLeft: -1, Home: -index, End: tabs.length - 1 - index }
      if (!(event.key in moves)) return
      event.preventDefault()
      select(tabs[(index + moves[event.key] + tabs.length) % tabs.length], { focus: true })
    })
  })

  const fromHash = location.hash && tabs.find((tab) => `#${tab.dataset.batonTab}` === location.hash)
  const withErrors = tabs.find((tab) => panelOf(tab)?.hasAttribute('data-errors') || panelOf(tab)?.querySelector('.errorlist, .errors'))
  const initial = withErrors || fromHash
  if (initial) select(initial, { updateHash: Boolean(fromHash && !withErrors) })
  Dispatcher.emit('onTabsReady', { tabs: tabs.map((tab) => tab.dataset.batonTab) }, { sticky: true })
})

function snapshot (form) {
  const entries = []
  for (const element of form.elements) {
    if (!element.name || element.type === 'submit' || element.type === 'button' || element.closest('[data-baton-excluded]')) continue
    if (element.name === 'csrfmiddlewaretoken') continue
    if (element.type === 'checkbox' || element.type === 'radio') entries.push(`${element.name}=${element.checked}`)
    else if (element.type === 'file') entries.push(`${element.name}=${element.files?.length || 0}`)
    else if (element.tagName === 'SELECT') entries.push(`${element.name}=${[...element.selectedOptions].map((o) => o.value).join(',')}`)
    else entries.push(`${element.name}=${element.value}`)
  }
  return entries.join('&')
}

// The save bar: shows when the form has unsaved changes, warns before leaving
// them (CONFIRM_UNSAVED_CHANGES), saves with ⌘S / Ctrl+S.
controller('submit-bar', (bar, { config }) => {
  const form = bar.closest('form')
  if (!form) return
  const indicator = $('.baton-unsaved', bar)
  let initial = null
  let submitting = false

  const isDirty = () => initial !== null && snapshot(form) !== initial
  const update = () => {
    if (indicator) indicator.hidden = !isDirty()
  }

  // after the widgets of Django (SelectFilter, calendar…) have built themselves
  window.addEventListener('load', () => {
    initial = snapshot(form)
    update()
  })
  form.addEventListener('input', update)
  form.addEventListener('change', update)
  document.addEventListener('formset:added', update)
  document.addEventListener('formset:removed', update)
  form.addEventListener('submit', () => { submitting = true })

  if (config.confirmUnsavedChanges) {
    window.addEventListener('beforeunload', (event) => {
      if (!submitting && isDirty()) event.preventDefault()
    })
  }

  document.addEventListener('keydown', (event) => {
    if (event.key.toLowerCase() !== 's' || !(event.metaKey || event.ctrlKey) || event.altKey) return
    const button = $('input[name="_continue"], button[name="_continue"]', form) || $('input[name="_save"], button[name="_save"]', form)
    if (!button) return
    event.preventDefault()
    button.click()
  })
})

// After a failed save, the first field with an error gets the focus.
controller('submit-bar', (bar) => {
  const form = bar.closest('form')
  const first = form && $('.errors input:not([type="hidden"]), .errors select, .errors textarea', form)
  if (!first) return
  requestAnimationFrame(() => {
    first.focus({ preventScroll: true })
    first.closest('.form-row')?.scrollIntoView({ block: 'center' })
  })
})
