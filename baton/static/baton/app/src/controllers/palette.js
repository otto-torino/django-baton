/**
 * The command palette (⌘K / Ctrl+K): go to a page, add an object, reopen one
 * changed lately, run a command, or search with SEARCH_FIELD.
 *
 * The pages, the add actions and the recent objects come from the server
 * (json_script#baton-palette-data, see baton/palette.py); the commands are
 * here. A project adds its own items with Baton.palette.register({ id, group,
 * label, detail, icon, keywords, url | action }).
 */
import { controller } from '../core/controllers'
import Dispatcher from '../core/dispatcher'
import { $, debounce, jsonScript } from '../core/dom'
import { t } from '../core/i18n'
import { icon } from '../core/icons'
import theme from '../core/theme'
import { pinnedPages } from './personal'

const GROUPS = ['pinned', 'recent', 'pages', 'add', 'commands', 'custom', 'results']
const LIMIT = 8
const registered = []

export const palette = {
  register (item) {
    registered.push({ group: 'custom', ...item })
  },
  open () {
    $('#baton-palette')?.batonOpen?.()
  },
}

const isMac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent)

const typing = (target) => target instanceof HTMLElement &&
  (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName))

// Higher is better, 0 is no match: a prefix, then the start of a word, then
// anywhere, then the letters in order.
function score (text, query) {
  const haystack = text.toLowerCase()
  const needle = query.toLowerCase().trim()
  if (!needle) return 1
  const index = haystack.indexOf(needle)
  if (index === 0) return 100
  if (index > 0) return (/[\s/_-]/.test(haystack[index - 1]) ? 80 : 60) - index * 0.1
  let from = 0
  let last = -2
  let total = 0
  for (const char of needle.replace(/\s+/g, '')) {
    const found = haystack.indexOf(char, from)
    if (found < 0) return 0
    total += found === last + 1 ? 3 : 1
    last = found
    from = found + 1
  }
  return 10 + total
}

function commands (links) {
  const list = [
    { id: 'theme-light', label: t('paletteThemeLight'), icon: icon('sun'), keywords: 'theme light', action: () => theme.setPreference('light') },
    { id: 'theme-dark', label: t('paletteThemeDark'), icon: icon('moon'), keywords: 'theme dark', action: () => theme.setPreference('dark') },
    { id: 'theme-auto', label: t('paletteThemeSystem'), icon: icon('monitor'), keywords: 'theme system auto', action: () => theme.setPreference('auto') },
  ]
  const toggle = $('[data-baton-sidebar-toggle]')
  if (toggle && window.matchMedia('(min-width: 64rem)').matches) {
    const collapsed = document.documentElement.dataset.sidebar === 'collapsed'
    list.push({ id: 'sidebar', label: t(collapsed ? 'expandSidebar' : 'collapseSidebar'), icon: icon('panel-left-close'), keywords: 'sidebar menu', action: () => toggle.click() })
  }
  if (links.site) list.push({ id: 'site', label: t('paletteViewSite'), icon: icon('external-link'), url: links.site })
  if (links.passwordChange) list.push({ id: 'password', label: t('paletteChangePassword'), icon: icon('key-round'), url: links.passwordChange })
  const logout = $('#logout-form')
  if (logout) list.push({ id: 'logout', label: t('paletteLogOut'), icon: icon('log-out'), keywords: 'logout sign out exit', action: () => logout.requestSubmit() })
  return list.map((item) => ({ group: 'commands', ...item }))
}

controller('palette', (dialog) => {
  const data = jsonScript('baton-palette-data', { items: [], search: null, links: {} })
  const input = $('.b-palette-input', dialog)
  const results = $('.b-palette-results', dialog)
  let options = []
  let active = 0
  let remote = []
  let remoteState = 'idle' // idle | loading | done
  let request = null

  const groupLabel = {
    pinned: t('pinned'),
    recent: t('paletteRecent'),
    pages: t('palettePages'),
    add: t('paletteAdd'),
    commands: t('paletteCommands'),
    custom: t('paletteCommands'),
    results: t('paletteResults'),
  }

  const allItems = () => [
    ...pinnedPages().map((page) => ({ ...page, group: 'pinned' })),
    ...data.items,
    ...commands(data.links || {}),
    ...registered,
  ]

  const pick = (query) => {
    const scored = allItems()
      .map((item) => ({
        item,
        score: query
          ? Math.max(score(item.label, query), score(`${item.keywords || ''} ${item.detail || ''}`, query) * 0.6)
          : 1,
      }))
      .filter(({ score: value }) => value > 0)
    const groups = []
    for (const group of GROUPS) {
      const items = scored.filter(({ item }) => item.group === group)
      if (query) items.sort((a, b) => b.score - a.score)
      // without a query: what was changed lately, the pages, the commands
      const limit = query ? LIMIT : { pinned: 8, recent: 5, pages: 12, add: 0, commands: 10, custom: 10 }[group] ?? LIMIT
      if (items.length && limit) groups.push({ group, best: items[0].score, items: items.slice(0, limit).map(({ item }) => item) })
    }
    // with a query, the group of the best match first
    if (query) groups.sort((a, b) => b.best - a.best)
    const byGroup = new Map(groups.map(({ group, items }) => [group, items]))
    if (query && remote.length) byGroup.set('results', remote)
    return byGroup
  }

  const render = () => {
    const query = input.value
    const groups = pick(query)
    options = []
    results.replaceChildren()
    for (const [group, items] of groups) {
      const section = document.createElement('div')
      section.className = 'b-palette-group'
      section.setAttribute('role', 'group')
      const heading = document.createElement('div')
      heading.className = 'b-palette-heading'
      heading.id = `baton-palette-group-${group}`
      heading.textContent = groupLabel[group]
      section.setAttribute('aria-labelledby', heading.id)
      section.append(heading)
      for (const item of items) {
        const option = document.createElement('div')
        option.className = 'b-palette-item'
        option.id = `baton-palette-option-${options.length}`
        option.setAttribute('role', 'option')
        // the icon is Baton's markup (server or bundled), the texts are text
        option.innerHTML = `<span class="b-palette-icon">${item.icon || icon('file-text')}</span><span class="b-palette-label"></span><span class="b-palette-detail"></span>${icon('corner-down-left', 'b-palette-enter')}`
        option.querySelector('.b-palette-label').textContent = item.label
        option.querySelector('.b-palette-detail').textContent = item.detail || ''
        const index = options.length
        option.addEventListener('mousemove', () => { if (active !== index) setActive(index) })
        option.addEventListener('click', () => run(item))
        options.push({ item, element: option })
        section.append(option)
      }
      results.append(section)
    }
    if (query && remoteState === 'loading') {
      results.append(Object.assign(document.createElement('p'), { className: 'b-palette-status', textContent: t('paletteSearching') }))
    } else if (!options.length) {
      results.append(Object.assign(document.createElement('p'), { className: 'b-palette-status', textContent: t('paletteNoResults', { query }) }))
    }
    setActive(Math.min(active, Math.max(options.length - 1, 0)))
  }

  const setActive = (index) => {
    options[active]?.element.removeAttribute('aria-selected')
    active = index
    const current = options[active]
    if (!current) {
      input.removeAttribute('aria-activedescendant')
      return
    }
    current.element.setAttribute('aria-selected', 'true')
    input.setAttribute('aria-activedescendant', current.element.id)
    current.element.scrollIntoView({ block: 'nearest' })
  }

  const run = (item) => {
    dialog.close()
    Dispatcher.emit('onPaletteRun', { item })
    if (item.action) {
      item.action()
    } else if (item.url) {
      const external = /^https?:\/\//.test(item.url) && new URL(item.url).origin !== location.origin
      if (external) window.open(item.url, '_blank', 'noopener')
      else window.location.href = item.url
    }
  }

  const search = debounce((query) => {
    request?.abort()
    if (!data.search?.url || query.trim().length < 2) {
      remote = []
      remoteState = 'idle'
      render()
      return
    }
    request = new AbortController()
    fetch(`${data.search.url}${data.search.url.includes('?') ? '&' : '?'}text=${encodeURIComponent(query.trim())}`, {
      credentials: 'same-origin',
      signal: request.signal,
      headers: { Accept: 'application/json' },
    })
      .then((response) => (response.ok ? response.json() : { data: [] }))
      .then((json) => {
        if (input.value !== query) return
        remote = (json.data || []).filter((item) => item && item.url && item.label).slice(0, LIMIT).map((item) => ({
          group: 'results',
          label: String(item.label),
          url: String(item.url),
          detail: data.search.label || '',
        }))
        remoteState = 'done'
        render()
      })
      .catch((error) => {
        if (error.name === 'AbortError') return
        remote = []
        remoteState = 'done'
        render()
      })
  }, 250)

  input.addEventListener('input', () => {
    active = 0
    remote = []
    remoteState = data.search?.url && input.value.trim().length >= 2 ? 'loading' : 'idle'
    render()
    search(input.value)
  })

  input.addEventListener('keydown', (event) => {
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault()
      if (!options.length) return
      const step = event.key === 'ArrowDown' ? 1 : -1
      setActive((active + step + options.length) % options.length)
    } else if (event.key === 'Enter') {
      event.preventDefault()
      if (options[active]) run(options[active].item)
    } else if (event.key === 'Home' && event.ctrlKey) {
      setActive(0)
    } else if (event.key === 'End' && event.ctrlKey) {
      setActive(options.length - 1)
    }
  })

  // a click on the backdrop closes it
  dialog.addEventListener('click', (event) => {
    if (event.target === dialog) dialog.close()
  })

  const open = () => {
    if (dialog.open) return
    input.value = ''
    active = 0
    remote = []
    remoteState = 'idle'
    render()
    dialog.showModal()
    input.focus()
    Dispatcher.emit('onPaletteOpen')
  }
  dialog.batonOpen = open

  document.addEventListener('keydown', (event) => {
    if (event.key.toLowerCase() === 'k' && (event.metaKey || event.ctrlKey) && !event.altKey) {
      event.preventDefault()
      if (dialog.open) dialog.close()
      else open()
      return
    }
    // "/" opens it where the page has no search of its own (a changelist)
    if (event.key === '/' && !typing(event.target) && !event.metaKey && !event.ctrlKey && !$('#searchbar')) {
      event.preventDefault()
      open()
    }
  })

  for (const trigger of document.querySelectorAll('[data-baton-open-palette]')) {
    trigger.addEventListener('click', open)
    const shortcut = $('[data-baton-shortcut]', trigger)
    if (shortcut) shortcut.textContent = isMac ? '⌘ K' : 'Ctrl K'
  }
})
