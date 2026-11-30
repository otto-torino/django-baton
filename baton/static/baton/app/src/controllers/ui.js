/**
 * Generic behaviours of the markup.
 *
 * - dialog: a <dialog> opened by any [data-baton-open="its id"] button, closed
 *   by its [data-baton-close] buttons, Escape or a click on the backdrop;
 * - navigate-select: a <select> whose options are urls, followed on change.
 */
import { controller } from '../core/controllers'
import { on } from '../core/dom'

let openersBound = false

function bindOpeners () {
  if (openersBound) return
  openersBound = true
  on(document, 'click', '[data-baton-open]', (event, button) => {
    const dialog = document.getElementById(button.dataset.batonOpen)
    if (!(dialog instanceof HTMLDialogElement)) return
    event.preventDefault()
    if (!dialog.open) dialog.showModal()
  })
}

controller('dialog', (dialog) => {
  bindOpeners()
  on(dialog, 'click', '[data-baton-close]', () => dialog.close())
  // a click on the backdrop lands on the dialog element itself
  dialog.addEventListener('click', (event) => {
    if (event.target === dialog) dialog.close()
  })
  dialog.addEventListener('close', () => {
    document.querySelector(`[data-baton-open="${dialog.id}"]`)?.focus()
  })
})

/**
 * popover: a [popover] panel placed under the button that opens it
 * (popovertarget), aligned to its end edge and kept inside the window.
 * data-baton-placement="top" places it above instead.
 */
export function placePopover (panel, invoker) {
  const anchor = invoker.getBoundingClientRect()
  const box = panel.getBoundingClientRect()
  const gap = 6
  const margin = 8
  // what is fixed at the bottom of the window (the save bar) covers the page
  const bar = document.querySelector('.baton-submit-bar.is-fixed')
  const bottom = window.innerHeight - margin - (bar ? bar.getBoundingClientRect().height : 0)
  let top = panel.dataset.batonPlacement === 'top' ? anchor.top - box.height - gap : anchor.bottom + gap
  if (top + box.height > bottom) top = Math.max(margin, anchor.top - box.height - gap)
  // aligned to the end of the invoker, or to its start (data-baton-align="start")
  const rtl = document.documentElement.dir === 'rtl'
  const start = panel.dataset.batonAlign === 'start'
  let left = start !== rtl ? anchor.left : anchor.right - box.width
  left = Math.min(Math.max(margin, left), window.innerWidth - box.width - margin)
  panel.style.top = `${Math.round(top)}px`
  panel.style.left = `${Math.round(left)}px`
}

controller('popover', (panel) => {
  panel.addEventListener('toggle', (event) => {
    if (event.newState !== 'open') return
    const invoker = document.querySelector(`[popovertarget="${panel.id}"]`)
    if (invoker) placePopover(panel, invoker)
  })
})

// a button that shows and hides the password of its field
controller('password-toggle', (wrapper) => {
  const input = wrapper.querySelector('input')
  const button = wrapper.querySelector('[data-baton-password-toggle]')
  if (!input || !button) return
  button.addEventListener('click', () => {
    const shown = input.type === 'password'
    input.type = shown ? 'text' : 'password'
    button.setAttribute('aria-pressed', String(shown))
    input.focus()
  })
})

controller('navigate-select', (select) => {
  select.addEventListener('change', () => {
    if (select.value) window.location.href = select.value
  })
})
