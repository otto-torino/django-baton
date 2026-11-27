/**
 * Changelist rows ordered by dragging (BatonSortableMixin): the order is saved
 * as soon as a row is dropped, or when the arrow keys stop, then the page
 * reloads with the new numbers.
 */
import Sortable from 'sortablejs'
import { controller } from '../core/controllers'
import { $, $$, jsonScript } from '../core/dom'
import { t } from '../core/i18n'
import { notify } from '../core/toasts'

const FOCUS_KEY = 'baton-cl-sort-focus'
const KEYBOARD_DELAY = 800

function csrfToken () {
  const input = $('input[name=csrfmiddlewaretoken]')
  if (input) return input.value
  const cookie = document.cookie.split('; ').find((item) => item.startsWith('csrftoken='))
  return cookie ? decodeURIComponent(cookie.split('=')[1]) : ''
}

// the edits of list_editable would be lost with the reload
function hasUnsavedChanges () {
  return $$('#result_list input, #result_list select, #result_list textarea').some((field) => {
    if (field.name === '_selected_action') return false
    if (field.type === 'checkbox' || field.type === 'radio') return field.checked !== field.defaultChecked
    if (field.tagName === 'SELECT') return [...field.options].some((option) => option.selected !== option.defaultSelected)
    return field.value !== field.defaultValue
  })
}

controller('changelist', () => {
  const config = jsonScript('baton-sortable')
  const tbody = $('#result_list tbody')
  if (!config || !tbody) return
  const handles = $$('.baton-cl-sort-handle', tbody)

  if (!config.can_change) {
    handles.forEach((handle) => handle.remove())
    return
  }

  if (!config.ordered) {
    const header = $('#result_list thead th.column-baton_sortable_handle')
    const label = header ? header.textContent.trim() : ''
    const message = t('sortNotOrdered') + (label ? ` «${label}»` : '')
    handles.forEach((handle) => {
      handle.disabled = true
      handle.title = message
      handle.removeAttribute('aria-label')
    })
    const notice = document.createElement('p')
    notice.className = 'baton-cl-sort-notice m-0 flex flex-wrap items-center gap-x-2 border-b border-line bg-muted/60 px-4 py-2 text-[0.8125rem] text-fg-muted'
    const link = document.createElement('a')
    link.href = config.reset_url
    link.className = 'font-medium'
    link.textContent = t('sortReset')
    notice.append(message + '.', link)
    $('#result_list').closest('.results')?.before(notice)
    return
  }

  const order = () => $$('.baton-cl-sort-handle', tbody).map((handle) => handle.dataset.pk)
  const initial = order()
  let keyboardTimer

  const revert = () => {
    const rows = new Map([...tbody.children].map((row) => [$('.baton-cl-sort-handle', row)?.dataset.pk, row]))
    initial.forEach((pk) => tbody.append(rows.get(pk)))
  }

  const save = (row) => {
    const current = order()
    if (current.join() === initial.join()) return
    if (hasUnsavedChanges()) {
      revert()
      notify('warning', t('sortUnsaved'))
      return
    }
    try {
      sessionStorage.setItem(FOCUS_KEY, `${location.pathname}#${$('.baton-cl-sort-handle', row)?.dataset.pk}`)
    } catch {
      // no storage: the focus stays on the page
    }
    sortable.option('disabled', true)
    fetch(config.url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken() },
      body: JSON.stringify({ order: current }),
      credentials: 'same-origin',
    })
      .then((response) => response.json().catch(() => ({})).then((data) => {
        if (!response.ok) throw new Error(data.error || t('sortError'))
        location.reload()
      }))
      .catch((error) => {
        revert()
        sortable.option('disabled', false)
        notify('error', error.message || t('sortError'))
      })
  }

  // used by save(), which runs only after a drop or a key
  const sortable = new Sortable(tbody, {
    handle: '.baton-cl-sort-handle',
    draggable: 'tr',
    animation: 150,
    ghostClass: 'baton-sort-ghost',
    onEnd: (event) => save(event.item),
  })

  handles.forEach((handle) => handle.addEventListener('keydown', (event) => {
    if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown') return
    event.preventDefault()
    const row = handle.closest('tr')
    const sibling = event.key === 'ArrowUp' ? row.previousElementSibling : row.nextElementSibling
    if (!sibling) return
    if (event.key === 'ArrowUp') sibling.before(row)
    else sibling.after(row)
    handle.focus()
    clearTimeout(keyboardTimer)
    keyboardTimer = setTimeout(() => save(row), KEYBOARD_DELAY)
  }))

  // after the reload of a move from the keyboard, back on the moved row
  let target
  try {
    target = sessionStorage.getItem(FOCUS_KEY)
    sessionStorage.removeItem(FOCUS_KEY)
  } catch {
    return
  }
  if (target?.startsWith(`${location.pathname}#`)) {
    const pk = target.slice(location.pathname.length + 1)
    handles.find((handle) => handle.dataset.pk === pk)?.focus()
  }
})
