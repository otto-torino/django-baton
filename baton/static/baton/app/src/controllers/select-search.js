/**
 * Long selects get a search.
 *
 * A <select> with more options than BATON['SELECT_SEARCH_THRESHOLD'] (the
 * empty one aside) shows as a button with its value, which opens the panel of
 * the switches of the breadcrumbs (.baton-switcher): a search field, the
 * options filtered while typing, the chosen one checked. The select stays in
 * the form, hidden: it is still what is submitted, what Django's scripts read
 * and change (the links of related fields, a new object from their popup), and
 * the button follows it. Not for the multiple selects, the autocomplete fields
 * of Django (select2), the empty form of the inlines, or a select with
 * data-baton-native-select.
 */
import { enhance } from '../core/controllers'
import { $$ } from '../core/dom'
import { t } from '../core/i18n'
import { icon } from '../core/icons'
import { listKeys, matches, terms } from '../core/search-list'
import { placePopover } from './ui'

const SKIP = '[multiple], [size]:not([size="0"]):not([size="1"]), .admin-autocomplete, .select2-hidden-accessible, [data-baton-native-select], [data-baton-select-search]'
// the options listed at once: the others wait for the search
const LIMIT = 200
const enhanced = new WeakSet()
let count = 0

enhance((root, { config }) => {
  const threshold = Number(config?.selectSearchThreshold)
  if (!threshold || threshold < 1) return
  const selects = root instanceof HTMLSelectElement ? [root] : $$('select', root)
  for (const select of selects) {
    if (enhanced.has(select) || select.matches(SKIP)) continue
    // the template of the new inline rows: its copies are enhanced when added
    if (select.closest('.empty-form, [id$="-empty"]')) continue
    if ([...select.options].filter((option) => option.value !== '').length <= threshold) continue
    enhanced.add(select)
    searchable(select)
  }
})

function searchable (select) {
  const id = `baton-select-${++count}`

  const trigger = document.createElement('button')
  trigger.type = 'button'
  trigger.id = `${id}-trigger`
  trigger.className = 'b-select b-select-search'
  trigger.setAttribute('popovertarget', `${id}-panel`)
  trigger.setAttribute('aria-expanded', 'false')
  const value = document.createElement('span')
  value.className = 'truncate'
  trigger.append(value)

  // the markup of baton/model_switcher.html
  const panel = document.createElement('div')
  panel.id = `${id}-panel`
  panel.popover = 'auto'
  panel.className = 'b-popover baton-switcher b-select-search-panel'
  panel.dataset.batonAlign = 'start'
  panel.innerHTML = `<div class="p-2">
      <div class="relative">
        <span class="pointer-events-none absolute inset-y-0 start-3 flex items-center text-fg-muted">${icon('search', 'size-4')}</span>
        <input type="search" class="b-input ps-9" autocomplete="off" spellcheck="false">
      </div>
    </div>
    <ul class="baton-switcher-list"></ul>
    <p class="m-0 px-3 py-2 text-sm text-fg-muted" hidden></p>`
  const search = panel.querySelector('input')
  const list = panel.querySelector('ul')
  const status = panel.querySelector('p')
  search.placeholder = t('selectSearch')

  // the name of the field: its label (then the value, on the button), or the one the select had
  const label = select.labels?.[0]
  if (label) {
    if (!label.id) label.id = `${id}-label`
    trigger.setAttribute('aria-labelledby', `${label.id} ${trigger.id}`)
    search.setAttribute('aria-labelledby', label.id)
    list.setAttribute('aria-labelledby', label.id)
  } else if (select.getAttribute('aria-label')) {
    trigger.setAttribute('aria-label', select.getAttribute('aria-label'))
    search.setAttribute('aria-label', select.getAttribute('aria-label'))
    list.setAttribute('aria-label', select.getAttribute('aria-label'))
  }
  for (const attribute of ['aria-describedby', 'aria-invalid']) {
    if (select.hasAttribute(attribute)) trigger.setAttribute(attribute, select.getAttribute(attribute))
  }

  // after the select: Django finds the links of a related field among the siblings that follow it
  select.after(trigger, panel)
  select.classList.add('b-select-search-native')
  select.tabIndex = -1
  select.setAttribute('aria-hidden', 'true')
  select.dataset.batonSelectSearch = ''

  let shown = []

  const show = () => {
    const chosen = select.selectedOptions[0]
    const empty = !chosen || chosen.value === ''
    value.textContent = chosen ? chosen.text : ''
    trigger.classList.toggle('is-empty', empty)
    trigger.disabled = select.disabled
  }

  const render = () => {
    const words = terms(search.value)
    const found = [...select.options].filter((option) => !words.length || (option.value !== '' && matches(option.text, words)))
    shown = found.slice(0, LIMIT)
    list.replaceChildren(...shown.map((option, index) => {
      const item = document.createElement('li')
      const button = document.createElement('button')
      button.type = 'button'
      button.className = 'b-menu-item'
      button.dataset.index = String(index)
      const chosen = option.selected && option.value !== ''
      if (chosen) button.setAttribute('aria-current', 'true')
      if (option.value === '') button.classList.add('text-fg-muted')
      button.disabled = option.disabled || Boolean(option.parentElement?.disabled)
      const group = option.parentElement instanceof HTMLOptGroupElement ? option.parentElement.label : ''
      button.innerHTML = `${chosen ? icon('check', 'size-4 shrink-0') : '<span class="size-4 shrink-0"></span>'}<span class="truncate"></span>`
      button.lastChild.textContent = group ? `${group} › ${option.text}` : option.text
      item.append(button)
      return item
    }))
    const more = found.length - shown.length
    status.textContent = !found.length ? t('selectSearchNoResults') : more > 0 ? t('selectSearchMore', { count: more }) : ''
    status.hidden = !status.textContent
  }

  const choose = (index) => {
    const option = shown[index]
    if (!option) return
    const changed = !option.selected
    option.selected = true
    panel.hidePopover()
    trigger.focus()
    show()
    if (changed) {
      select.dispatchEvent(new Event('input', { bubbles: true }))
      select.dispatchEvent(new Event('change', { bubbles: true }))
    }
  }

  panel.addEventListener('toggle', (event) => {
    const open = event.newState === 'open'
    trigger.setAttribute('aria-expanded', String(open))
    if (!open) {
      search.value = ''
      // closed from the panel: the focus back on the field
      if (!document.activeElement || document.activeElement === document.body || panel.contains(document.activeElement)) trigger.focus()
      return
    }
    // as wide as the field, at least as the switches
    panel.style.width = `${Math.max(trigger.getBoundingClientRect().width, 288)}px`
    render()
    placePopover(panel, trigger)
    search.focus()
    list.querySelector('[aria-current]')?.scrollIntoView({ block: 'nearest' })
  })
  // the list changes while typing: the panel moves to stay inside the window
  search.addEventListener('input', () => {
    render()
    placePopover(panel, trigger)
  })
  list.addEventListener('click', (event) => {
    const button = event.target.closest('button[data-index]')
    if (button) choose(Number(button.dataset.index))
  })
  listKeys(panel, search, () => $$('button:not(:disabled)', list))

  // on the closed field, as on a select: the arrows open it, a letter starts the search
  const openWith = (text) => {
    if (!panel.matches(':popover-open')) panel.showPopover()
    // now, not at the toggle event: the next keys go to the search
    search.focus()
    if (text) {
      search.value = text
      search.dispatchEvent(new Event('input'))
    }
  }
  trigger.addEventListener('keydown', (event) => {
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault()
      openWith('')
    } else if (event.key.length === 1 && event.key !== ' ' && !event.ctrlKey && !event.metaKey && !event.altKey) {
      event.preventDefault()
      openWith(event.key)
    }
  })

  // the page moves under an open panel: it follows the field
  const follow = () => {
    if (panel.matches(':popover-open')) placePopover(panel, trigger)
  }
  window.addEventListener('scroll', follow, { capture: true, passive: true })
  window.addEventListener('resize', follow, { passive: true })

  // the select, focused by its label, the summary of the errors or a script, hands over to the button
  select.addEventListener('focus', () => trigger.focus())
  select.addEventListener('invalid', (event) => {
    event.preventDefault()
    trigger.setAttribute('aria-invalid', 'true')
    trigger.focus()
  })

  // changed by Django's scripts (a new related object) or another script
  select.addEventListener('change', () => {
    trigger.removeAttribute('aria-invalid')
    show()
  })
  new MutationObserver(() => {
    show()
    if (panel.matches(':popover-open')) render()
  }).observe(select, { childList: true, subtree: true, attributes: true, attributeFilter: ['disabled', 'selected', 'label'] })
  // setting select.value from a script fires no event: read it again when the field is reached
  trigger.addEventListener('focus', show)

  show()
}
