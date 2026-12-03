/**
 * The changelist: filters drawer, search shortcut, bulk actions bar.
 */
import { controller } from '../core/controllers'
import { $, $$, jsonScript, on } from '../core/dom'

const FILTERS_OPEN = 'baton-filters-open'

function storage (action, value) {
  try {
    if (action === 'set') sessionStorage.setItem(FILTERS_OPEN, value)
    else if (action === 'remove') sessionStorage.removeItem(FILTERS_OPEN)
    else return sessionStorage.getItem(FILTERS_OPEN)
  } catch {
    return null
  }
}

// Every filter is a link: choosing one reloads the page. The drawer opens
// again on the new page, so several filters are chosen in a row.
controller('filters-drawer', (drawer) => {
  if (storage('get') === location.pathname) {
    // no slide-in: it was already open before the navigation
    drawer.style.transition = 'none'
    drawer.showModal()
    requestAnimationFrame(() => requestAnimationFrame(() => drawer.style.removeProperty('transition')))
  }
  storage('remove')
  on(drawer, 'click', 'a[href]', () => storage('set', location.pathname))
  on(drawer, 'change', 'select', () => storage('set', location.pathname))
  on(drawer, 'submit', 'form', (_event, form) => {
    storage('set', location.pathname)
    // an emptied text input (InputFilter) clears its filter, instead of sending it empty
    for (const input of form.querySelectorAll('input[type="text"], input[type="search"]')) {
      if (input.name && !input.value.trim()) input.disabled = true
    }
  })
  // django-admin-rangefilter navigates by itself, with no submit
  on(drawer, 'click', 'input[type="submit"], input[type="reset"]', () => storage('set', location.pathname))

  // Django places its calendar and clock by the page, beside the button: in
  // the drawer, fixed at the edge of the window, they would go out of it.
  // Django stops the click on the button: it is caught on its way down, the
  // box placed once Django opened it.
  drawer.addEventListener('click', (event) => {
    const button = event.target.closest?.('.datetimeshortcuts button')
    const [, kind, num] = button?.id.match(/^(calendar|clock)link(\d+)$/) || []
    const box = kind && document.getElementById(`${kind}box${num}`)
    if (box) requestAnimationFrame(() => placeInDrawer(box, button, drawer))
  }, true)
})

// under the button (above, without room), end-aligned with it, inside the drawer
function placeInDrawer (box, button, drawer) {
  const anchor = button.getBoundingClientRect()
  const frame = drawer.getBoundingClientRect()
  const { width, height } = box.getBoundingClientRect()
  const gap = 6
  const margin = 8
  let top = anchor.bottom + gap
  if (top + height > frame.bottom - margin) top = Math.max(frame.top + margin, anchor.top - height - gap)
  const left = Math.min(Math.max(frame.left + margin, anchor.right - width), frame.right - width - margin)
  // whatever its containing block: moved by the distance from where it is
  const now = box.getBoundingClientRect()
  box.style.top = `${Math.round(box.offsetTop + top - now.top)}px`
  box.style.left = `${Math.round(box.offsetLeft + left - now.left)}px`
}

// "/" focuses the search, Escape leaves it.
controller('changelist-search', (form) => {
  const input = $('#searchbar', form)
  if (!input) return
  document.addEventListener('keydown', (event) => {
    const target = event.target
    const typing = target instanceof HTMLElement && (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName))
    if (event.key === '/' && !typing && !event.metaKey && !event.ctrlKey && !event.altKey) {
      event.preventDefault()
      input.focus()
      input.select()
    }
  })
  input.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') input.blur()
  })
})

// The actions bar appears while rows are selected. Django's actions.js keeps
// handling the selection, the counter and the "select all" question.
controller('actions-bar', (bar) => {
  const list = $('#result_list')
  if (!list) return
  const across = () => $$('input.select-across', bar).some((input) => input.value === '1')
  const update = () => {
    const active = across() || $$('input.action-select:checked', list).length > 0
    bar.toggleAttribute('data-active', active)
  }
  list.addEventListener('change', update)
  bar.addEventListener('click', () => setTimeout(update))
  $('#action-toggle')?.addEventListener('click', () => setTimeout(update))

  on(bar, 'click', '[data-baton-deselect]', () => {
    const toggle = $('#action-toggle')
    if (toggle?.checked) {
      toggle.click()
    } else {
      for (const checkbox of $$('input.action-select:checked', list)) checkbox.click()
    }
    $('span.clear a', bar)?.click()
    update()
  })
  update()
})

// Columns the user can hide, remembered per changelist. The ModelAdmin can hide
// some by default (baton_cl_hidden_columns); a choice equal to the default is
// not stored, so the column follows the default if it changes.
controller('changelist', (changelist) => {
  const table = $('#result_list', changelist)
  const toggler = $('.changelist-columns-toggler', changelist)
  const list = $('.columns-toggle-list', changelist)
  if (!table || !toggler || !list) return

  const storageKey = `baton-hidden-columns:${location.pathname}`
  let choices = {}
  try {
    choices = JSON.parse(localStorage.getItem(storageKey)) || {}
  } catch {
    choices = {}
  }
  if (Array.isArray(choices)) {
    // the old format: the list of the hidden columns
    choices = Object.fromEntries(choices.map((key) => [key, true]))
  }
  const defaults = jsonScript('baton-hidden-columns', [])
  const isDefaultHidden = (key) => defaults.includes(key)
  const isHidden = (key) => (Object.hasOwn(choices, key) ? choices[key] : isDefaultHidden(key))
  const apply = (key, hidden) => {
    for (const cell of $$(`.column-${CSS.escape(key)}, .field-${CSS.escape(key)}`, table)) cell.classList.toggle('col-hidden', hidden)
  }
  const remember = (key, hide) => {
    const next = { ...choices }
    if (hide === isDefaultHidden(key)) Reflect.deleteProperty(next, key)
    else next[key] = hide
    choices = next
    try {
      localStorage.setItem(storageKey, JSON.stringify(choices))
    } catch {
      // no storage: the choice lasts for this page
    }
  }

  const firstRow = $('tbody tr', table)
  const columns = $$('thead th', table)
    .map((th) => ({ key: /(?:^|\s)column-(\S+)/.exec(th.className)?.[1], label: th.textContent.trim() }))
    .filter(({ key }) => key && key !== 'baton_sortable_handle')
    // the link column always stays: it leads to the object
    .filter(({ key }) => !firstRow?.querySelector(`.field-${CSS.escape(key)} > a`))
  if (!columns.length) return

  for (const { key, label } of columns) {
    apply(key, isHidden(key))
    const item = document.createElement('label')
    item.className = 'columns-toggle-item b-menu-item'
    item.htmlFor = `column-toggle-${key}`
    const checkbox = document.createElement('input')
    checkbox.type = 'checkbox'
    checkbox.id = `column-toggle-${key}`
    checkbox.className = 'b-checkbox'
    checkbox.checked = !isHidden(key)
    checkbox.addEventListener('change', () => {
      apply(key, !checkbox.checked)
      remember(key, !checkbox.checked)
    })
    const text = document.createElement('span')
    text.className = 'truncate'
    text.textContent = label
    item.append(checkbox, text)
    list.append(item)
  }
  toggler.hidden = false
})

// Attributes of the rows (baton_cl_rows_attributes): by default keyed by the
// pk of the row, or set on the elements of a selector (and their getParent).
// Bootstrap's table-* row classes of Baton 5 map onto Baton's row variants.
const ROW_VARIANTS = { 'table-success': 'row-success', 'table-info': 'row-info', 'table-warning': 'row-warning', 'table-danger': 'row-danger' }

controller('changelist', () => {
  const data = jsonScript('baton-rows-attributes')
  if (!data) return
  for (const [pk, { selector, getParent, ...attributes }] of Object.entries(data)) {
    const target = selector || `#result_list tr input[name=_selected_action][value="${CSS.escape(pk)}"]`
    const parent = getParent === undefined ? 'tr' : getParent
    for (const match of $$(target)) {
      const element = parent ? match.closest(parent) : match
      if (!element) continue
      for (const [name, value] of Object.entries(attributes)) {
        if (name === 'class') {
          const classes = String(value).split(/\s+/).filter(Boolean)
          element.classList.add(...classes, ...classes.map((item) => ROW_VARIANTS[item]).filter(Boolean))
        } else {
          element.setAttribute(name, value)
        }
      }
    }
  }
})

// The fields of list_editable have no label in Django: each takes the name of
// its column and of its row ("Published: Lorem ipsum").
controller('changelist', (changelist) => {
  const table = $('#result_list', changelist)
  if (!table) return
  const headers = $$('thead th', table)
  for (const field of $$('tbody td :is(input, select, textarea):not([type="hidden"])', table)) {
    if (field.labels?.length || field.hasAttribute('aria-label') || field.hasAttribute('aria-labelledby')) continue
    const cell = field.closest('td')
    const header = headers[cell.cellIndex]
    const column = (header?.querySelector('.text') || header)?.textContent.trim()
    const row = cell.parentElement.querySelector('th')?.textContent.trim()
    if (column) field.setAttribute('aria-label', row ? `${column}: ${row}` : column)
  }
})

// The header of the columns sticks under the header of the page, but only when
// the table fits in width: its box must not scroll sideways for that, and a
// wider table keeps scrolling sideways, without it. Checked again when the
// window or the columns (shown, hidden) change.
controller('changelist', (changelist) => {
  const box = $('.results', changelist)
  const table = box && $('#result_list', box)
  if (!table) return
  const check = () => {
    box.toggleAttribute('data-baton-sticky', table.scrollWidth <= box.clientWidth + 1)
  }
  check()
  new ResizeObserver(check).observe(box)
  new ResizeObserver(check).observe(table)
})
