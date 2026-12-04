/**
 * Inlines: a presentation of Django's existing forms. IDs, widget nodes,
 * permissions and management fields stay intact, and saving belongs to the
 * parent form. Stacked and tabular inlines share the rows' actions (a menu)
 * and their ordering (drag or keyboard, on a position, sort_order or order
 * field); a stacked row gets a header with a summary that opens its form, a
 * tabular one keeps its cells.
 */
import Sortable from 'sortablejs'
import Dispatcher from '../core/dispatcher'
import { $$ } from '../core/dom'
import { t } from '../core/i18n'
import { icon } from '../core/icons'
import { placePopover } from './ui'

const ORDER_FIELDS = ['position', 'sort_order', 'order']
  .map((name) => `input[type="number"][name$="-${name}"]`).join(', ')

let menus = 0

const element = (tag, className, content) => {
  const node = document.createElement(tag)
  if (className) node.className = className
  if (content) node.textContent = content
  return node
}

// a value of JSON, readable in one line: a list by how many it has (the
// points of a line on a map), an object by its plain values (a point:
// "lat: 45,06406; lng: 7,38488"), the numbers rounded
const readable = (data) => {
  if (Array.isArray(data)) return data.length ? t(data.length === 1 ? 'inlineSummaryItem' : 'inlineSummaryItems', { count: data.length.toLocaleString(lang()) }) : ''
  const number = (value) => typeof value === 'number' ? value.toLocaleString(lang(), { maximumFractionDigits: 5 }) : String(value)
  return Object.entries(data)
    .filter(([, value]) => value !== null && value !== '' && typeof value !== 'object')
    .map(([key, value]) => `${key}: ${number(value)}`)
    .join('; ')
}
const lang = () => document.documentElement.lang || undefined

// a color written as #rgb, #rrggbb (with alpha too): a dot of that color
const COLOR = /^#(?:[\da-f]{3,4}|[\da-f]{6}|[\da-f]{8})$/i
const swatch = (color) => {
  const dot = element('span', 'baton-inline-swatch')
  dot.style.backgroundColor = color
  dot.setAttribute('role', 'img')
  dot.setAttribute('aria-label', color)
  dot.title = color
  return dot
}

const plain = (value) => {
  if (!value) return ''
  try {
    const data = JSON.parse(value)
    if (Array.isArray(data?.blocks)) value = data.blocks.map((block) => block.data?.text || block.data?.caption || '').filter(Boolean).join(' · ')
    else if (data && typeof data === 'object') return readable(data)
  } catch {
    // ordinary text
  }
  return new DOMParser().parseFromString(value, 'text/html').body.textContent.replace(/\s+/g, ' ').trim()
}

const valueOf = (field) => {
  if (field.type === 'checkbox' || field.type === 'radio') return field.checked
  if (field.tagName === 'SELECT') return [...field.selectedOptions].map((option) => option.value).join('\n')
  return field.value
}

class InlineGroup {
  constructor (group, options) {
    this.group = group
    this.options = options
    this.tabular = group.dataset.inlineType === 'tabular'
    this.rows = []
    this.sortable = null
    group.classList.add(this.tabular ? 'baton-tabular' : 'baton-stacked')
    // Django makes an inline collapsible when "collapse" is a substring of its
    // classes: collapse-entry (which collapses the rows) is not a request to
    // collapse the whole group, unless collapse is there as a class too
    const module = group.querySelector('fieldset.module')
    const details = module?.querySelector(':scope > details')
    if (details && !module.classList.contains('collapse')) {
      details.open = true
      details.classList.add('baton-inline-not-collapsible')
    }
    // collapse-entry closes the saved rows; without it they start open
    this.collapsible = !this.tabular && Boolean(group.querySelector('.collapse-entry'))
    this.refresh()
    for (const type of ['input', 'change']) group.addEventListener(type, (event) => this.update(event.target.closest('.baton-inline-row')))
    group.closest('form')?.addEventListener('submit', () => this.saveOrder())
  }

  refresh () {
    // the rows in the order of the page, which a drag changes
    const selector = this.tabular ? 'tr.form-row:not(.empty-form)' : '.inline-related:not(.empty-form)'
    this.rows = $$(selector, this.group).filter((row) => row.closest('.js-inline-admin-formset') === this.group)
    this.rows.forEach((row) => {
      if (!row.batonInline) this.decorate(row)
      this.update(row)
    })
    if (this.tabular) this.fixTable()
    this.initSortable()
  }

  initSortable () {
    const list = this.rows.find((row) => row.batonInline?.order)?.parentElement
    if (this.sortable || !list) return
    this.sortable = new Sortable(list, {
      handle: '.baton-inline-handle',
      draggable: '.baton-inline-row',
      animation: 150,
      // the rows only change places among themselves, never with the errors
      // or the "add another" button
      onMove: (event) => event.related.classList.contains('baton-inline-row'),
      // the editors in iframes would take the drag events while a row passes
      onStart: () => this.group.classList.add('is-sorting'),
      onEnd: (event) => {
        this.group.classList.remove('is-sorting')
        this.placeErrors()
        this.refresh()
        this.saveOrder()
        event.item.querySelector('.baton-inline-handle')?.focus()
      },
    })
  }

  button (name, label, className) {
    const button = element('button', `b-btn b-btn-ghost b-btn-icon b-btn-sm baton-inline-action ${className}`)
    button.type = 'button'
    button.setAttribute('aria-label', t(label))
    button.title = t(label)
    button.innerHTML = icon(name)
    return button
  }

  decorate (row) {
    const original = this.tabular
      ? row.querySelector(':scope > td.original')
      : row.querySelector(':scope > h3, :scope > h2')
    if (!original) return
    row.classList.add('baton-inline-row', this.tabular ? 'baton-tabular-row' : 'baton-stacked-row')
    if (!this.tabular) row.parentElement.classList.add('baton-inline-list')
    original.classList.add('baton-inline-original-heading')
    const label = (this.tabular ? original.querySelector(':scope > p') : original.querySelector('.inline_label'))?.cloneNode(true)
    label?.querySelectorAll('a').forEach((link) => link.remove())
    const order = row.querySelector(ORDER_FIELDS)
    const previous = row.previousElementSibling
    row.batonInline = {
      name: row.classList.contains('has_original') ? label?.textContent.replace(/\s+/g, ' ').trim() : '',
      type: original.querySelector('b')?.textContent.replace(/:\s*$/, '').trim() || '',
      order: order && !order.disabled && !order.readOnly ? order : null,
      // the errors of a tabular row are a row of their own, which moves with it
      errors: previous?.classList.contains('row-form-errors') ? previous : null,
      initial: new Map([...row.querySelectorAll('input,textarea,select')].map((field) => [field, valueOf(field)])),
    }
    const links = [...original.querySelectorAll(this.tabular ? ':scope > p a' : 'a:not(.inline-deletelink)')]
    const handle = row.batonInline.order ? this.handle(row) : null
    // the handle and the menu set the order: its field is hidden, unless it
    // shows an error
    const orderBox = row.batonInline.order && (this.tabular
      ? row.batonInline.order.closest('td')
      : row.batonInline.order.closest('.fieldBox') || row.batonInline.order.closest('.form-row'))
    if (orderBox && !orderBox.querySelector('.errorlist')) orderBox.classList.add('baton-inline-order-cell')
    const menu = this.menu(row, links)
    if (this.tabular) this.decorateTabular(row, original, handle, menu)
    else this.decorateStacked(row, original, handle, menu)
  }

  decorateStacked (row, original, handle, menu) {
    original.classList.remove('entry-collapsed')
    const header = element('div', 'baton-inline-header')
    const main = element('button', 'baton-inline-main')
    main.type = 'button'
    const title = element('span', 'baton-inline-title')
    title.append(element('strong', 'baton-inline-name'))
    main.append(title, element('span', 'baton-inline-summary'))
    main.addEventListener('click', () => this.expand(row, row.classList.contains('is-collapsed')))
    header.append(main)
    if (handle) header.prepend(handle)
    const toggle = this.button('chevron-down', 'inlineEdit', 'baton-inline-toggle')
    toggle.addEventListener('click', () => this.expand(row, row.classList.contains('is-collapsed')))
    header.append(toggle)
    if (menu) header.append(menu)
    row.prepend(header)
    const firstExpanded = this.group.querySelector('.expand-first') && this.rows.indexOf(row) === 0
    this.expand(row, Boolean(!this.collapsible || row.querySelector('.errors, .errorlist') || firstExpanded || !row.classList.contains('has_original')))
  }

  // The first cell holds the handle and the name of a saved row, the last one
  // the menu, in place of the "Delete?" checkbox and the remove button
  decorateTabular (row, original, handle, menu) {
    if (handle) original.prepend(handle)
    if (row.batonInline.name) original.append(element('span', 'baton-inline-name', row.batonInline.name))
    let actions = row.querySelector(':scope > td.delete')
    if (!actions) {
      actions = element('td', 'delete')
      row.append(actions)
    }
    actions.classList.add('baton-inline-actions')
    if (menu) actions.append(menu)
  }

  handle (row) {
    const handle = this.button('grip-vertical', 'inlineMove', 'baton-inline-handle')
    handle.addEventListener('keydown', (event) => {
      if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown') return
      event.preventDefault()
      this.move(row, this.rows.indexOf(row) + (event.key === 'ArrowUp' ? -1 : 1))
    })
    return handle
  }

  // Django adds the remove button of the unsaved rows on its own, before or
  // after this script, so the menu looks for it when it is used
  menu (row, links) {
    const deletion = row.querySelector('input[name$="-DELETE"]')
    const isNew = !row.classList.contains('has_original')
    if (!deletion && !isNew && !links.length && !row.batonInline.order) return null
    const wrapper = element('div', 'baton-inline-dropdown')
    const trigger = this.button('ellipsis-vertical', 'inlineActions', 'baton-inline-menu')
    const panel = element('div', 'b-popover baton-inline-menu-panel w-52')
    panel.id = `baton-inline-menu-${++menus}`
    panel.popover = 'auto'
    trigger.popoverTargetElement = panel
    trigger.setAttribute('aria-haspopup', 'menu')
    panel.setAttribute('role', 'menu')
    panel.addEventListener('toggle', (event) => {
      if (event.newState !== 'open') return
      // the state of the remove button may have changed since the last update
      this.update(row)
      placePopover(panel, trigger)
    })
    const action = (label, callback, className = '') => {
      const button = element('button', `b-menu-item ${className}`, t(label))
      button.type = 'button'
      button.setAttribute('role', 'menuitem')
      button.addEventListener('click', () => {
        panel.hidePopover()
        callback()
      })
      panel.append(button)
      return button
    }
    if (row.batonInline.order) {
      action('inlineMoveUp', () => this.move(row, this.rows.indexOf(row) - 1))
      action('inlineMoveDown', () => this.move(row, this.rows.indexOf(row) + 1))
    }
    links.forEach((link) => {
      const copy = link.cloneNode(true)
      copy.className = 'b-menu-item'
      copy.setAttribute('role', 'menuitem')
      panel.append(copy)
    })
    if (deletion || isNew) {
      if (panel.children.length) panel.append(element('hr', 'b-separator'))
      action('inlineDelete', () => {
        const remove = row.querySelector('.inline-deletelink')
        if (deletion) {
          deletion.checked = !deletion.checked
          deletion.dispatchEvent(new Event('change', { bubbles: true }))
          if (deletion.checked && !this.tabular) this.expand(row, false)
        } else if (remove && remove.style.display !== 'none') {
          remove.click()
          this.refresh()
        }
      }, 'baton-inline-delete text-danger')
    }
    wrapper.append(trigger, panel)
    return wrapper
  }

  expand (row, expanded) {
    row.classList.toggle('is-collapsed', !expanded)
    row.querySelectorAll('.baton-inline-main, .baton-inline-toggle').forEach((button) => button.setAttribute('aria-expanded', String(expanded)))
  }

  update (row) {
    if (!row?.batonInline) return
    if (!this.tabular) this.summarize(row)
    const deletion = row.querySelector('input[name$="-DELETE"]')
    const deleted = deletion?.checked || false
    row.classList.toggle('is-deleted', deleted)
    // the menu panel is a popover, but it stays in the row
    const button = row.querySelector('.baton-inline-delete')
    if (button) {
      button.textContent = t(deleted ? 'inlineRestore' : 'inlineDelete')
      const remove = row.querySelector('.inline-deletelink')
      button.disabled = !deletion && (!remove || remove.style.display === 'none')
    }
  }

  summarize (row) {
    const { otherLanguages = [], defaultLanguage } = this.options
    const fields = $$('input[type="text"],input[type="email"],input[type="url"],input[type="color"],textarea,select', row)
      .filter((field) => !/subject_location$/.test(field.name))
      .filter((field) => !otherLanguages.some((language) => language !== defaultLanguage && field.name.endsWith(`_${language}`)))
    const values = fields.map((field) => field.tagName === 'SELECT'
      ? (field.value ? [...field.selectedOptions].map((option) => option.textContent).join(', ') : '')
      : plain(field.value)).filter(Boolean)
    const name = row.batonInline.name || values.find((value) => !COLOR.test(value))?.split(' · ')[0] || `${row.batonInline.type} ${this.rows.indexOf(row) + 1}`
    row.querySelector('.baton-inline-name').textContent = name
    const summaries = [...new Set(values.map((value) => value === name ? '' : value.startsWith(`${name} · `) ? value.slice(name.length + 3) : value).filter(Boolean))]
    const summary = row.querySelector('.baton-inline-summary')
    // the parts apart by a gap (inlines.css) and a space, which keeps them apart in the text read aloud
    summary.replaceChildren(...summaries.slice(0, 3).flatMap((value, index) => {
      const part = COLOR.test(value) ? swatch(value) : element('span', '', value)
      return index ? [' ', part] : [part]
    }))
    summary.hidden = !summaries.length
  }

  // The header of the column of the menu, and the cells that span the table,
  // as many as its columns: a row may have gained the cell of the menu
  fixTable () {
    const head = this.group.querySelector('thead tr')
    if (!head) return
    const columns = Math.max(...this.rows.map((row) => row.children.length), 0)
    if (columns > head.children.length) head.append(element('th', ''))
    const last = head.lastElementChild
    if (!last.classList.contains('baton-inline-actions')) {
      last.classList.add('baton-inline-actions')
      last.replaceChildren(element('span', 'sr-only', t('inlineActions')))
    }
    const name = this.rows.find((row) => row.batonInline?.order)?.batonInline.order.name.split('-').pop()
    if (name) head.querySelector(`.column-${name}`)?.classList.add('baton-inline-order-cell')
    this.group.querySelectorAll('tbody > tr:not(.baton-inline-row) > td[colspan]').forEach((cell) => { cell.colSpan = head.children.length })
  }

  // each row of errors back in front of its row, wherever a row was dropped
  placeErrors () {
    this.group.querySelectorAll('.baton-inline-row').forEach((row) => {
      if (row.batonInline?.errors) row.before(row.batonInline.errors)
    })
  }

  move (row, index) {
    const from = this.rows.indexOf(row)
    if (index < 0 || index >= this.rows.length || from === index) return
    const target = this.rows[index]
    if (index > from) target.after(row)
    else target.before(row)
    this.placeErrors()
    this.refresh()
    this.saveOrder()
    row.querySelector('.baton-inline-handle')?.focus()
  }

  saveOrder () {
    let position = 0
    this.rows.forEach((row) => {
      const field = row.batonInline?.order
      if (!field || row.querySelector('input[name$="-DELETE"]')?.checked) return
      // an untouched extra form must not become a new record by getting a
      // position: only saved rows and edited extras take part
      const changed = row.classList.contains('has_original') || [...row.querySelectorAll('input,textarea,select')].some((input) => {
        return input !== field && input.name && !input.name.endsWith('-DELETE') && input.type !== 'hidden' && valueOf(input) !== row.batonInline.initial.get(input)
      })
      field.value = changed ? position++ : row.batonInline.initial.get(field)
    })
  }
}

Dispatcher.register('onReady', () => {
  const config = window.Baton?.config || {}
  const groups = $$('.js-inline-admin-formset[data-inline-type="stacked"], .js-inline-admin-formset[data-inline-type="tabular"]')
    .map((group) => new InlineGroup(group, config))
  if (!groups.length) return
  for (const type of ['formset:added', 'formset:removed']) document.addEventListener(type, () => groups.forEach((group) => group.refresh()))
  window.addEventListener('message', (event) => {
    if (event.data?.type !== 'editor-data-update') return
    groups.forEach((group) => group.rows.forEach((row) => {
      if ([...row.querySelectorAll('iframe')].some((frame) => frame.contentWindow === event.source)) group.update(row)
    }))
  })
})
