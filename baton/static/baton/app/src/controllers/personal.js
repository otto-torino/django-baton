/**
 * Pinned and recent pages, on top of the sidebar.
 *
 * A changelist or a change form describes itself in json_script#baton-page
 * (url, label, detail, icon). Visiting it adds it to the recent pages; its
 * pin button ([data-baton-pin], next to the title) pins it. Both lists live
 * in the browser (localStorage), and the other tabs follow the changes. Each
 * user has their own, also on a browser where several log in.
 */
import { controller } from '../core/controllers'
import Dispatcher from '../core/dispatcher'
import { $$, jsonScript } from '../core/dom'
import { t } from '../core/i18n'
import { icon } from '../core/icons'
import { sectionOpen } from './shell'

// the keys of the lists: by user, with the id on the container (admin/base.html)
const PINNED = 'baton-pinned'
const RECENT = 'baton-recent'
let user = null
function keyFor (list) {
  if (user === null) {
    user = document.getElementById('baton-personal')?.dataset.batonUser || ''
    // the lists of the betas up to 6.0.0b4, one for the whole browser: whose
    // they were is not known, they could be of another user
    try {
      localStorage.removeItem(PINNED)
      localStorage.removeItem(RECENT)
    } catch {
      // no storage
    }
  }
  return `${list}:${user}`
}
const KEEP_RECENT = 12
const SHOW_RECENT = 5
const KEEP_PINNED = 30

// the icons come back from storage, which anything on the page could write:
// only the svg markup of baton_icon is put back as html
const SAFE_ICON = /^<svg class="b-icon[\w -]*" viewBox="0 0 24 24" aria-hidden="true">(\s*<(path|circle|rect|line|polyline|polygon|ellipse)(\s+[a-z-]+="[^"<>]*")*\s*\/>)*\s*<\/svg>$/

const isPath = (url) => typeof url === 'string' && url.startsWith('/') && !url.startsWith('//')
const valid = (page) => page && isPath(page.url) && typeof page.label === 'string'
const safeIcon = (svg) => (typeof svg === 'string' && SAFE_ICON.test(svg) ? svg : icon('file-text'))

// The pages are stored by their path without the language prefix (key), and
// shown with the prefix of the current page: a page pinned in English opens in
// Italian when the admin is in Italian. The pages of the menu take their
// current names (translated) from the data of the palette.
let site = null
function siteData () {
  if (!site) {
    const data = jsonScript('baton-palette-data', {})
    const languages = Array.isArray(data.languages) ? data.languages : []
    const keyOf = (url) => {
      const code = languages.find((language) => url.startsWith(`/${language}/`))
      return code ? url.slice(code.length + 1) : url
    }
    const pages = new Map()
    for (const item of data.items || []) {
      if (item.group === 'pages' && isPath(item.url)) pages.set(keyOf(item.url), item)
    }
    site = { prefix: typeof data.prefix === 'string' ? data.prefix : '', keyOf, pages }
  }
  return site
}

const keyOf = (url) => siteData().keyOf(url)

function read (key) {
  try {
    const list = JSON.parse(localStorage.getItem(keyFor(key)))
    // the pages stored before the key: it comes from their url
    return Array.isArray(list) ? list.filter(valid).map((page) => ({ ...page, key: isPath(page.key) ? page.key : keyOf(page.url) })) : []
  } catch {
    return []
  }
}

// the list an object belongs to: the longest page of the menu its path starts
// with (/admin/app/model/ for /admin/app/model/1/change/), not the dashboard
function listOf (key, pages) {
  let found = null
  for (const [pageKey, item] of pages) {
    if (key.startsWith(pageKey) && pageKey.split('/').length > 4 && (!found || pageKey.length > found[0].length)) found = [pageKey, item]
  }
  return found ? found[1] : null
}

// a stored page as shown: the current prefix, the current name of a page of
// the menu; an object, the current icon of its list
function shown (page) {
  const { prefix, pages } = siteData()
  const current = pages.get(page.key)
  const list = current ? null : listOf(page.key, pages)
  return {
    ...page,
    url: prefix + page.key,
    label: current ? String(current.label) : page.label,
    detail: current ? String(current.detail || '') : page.detail,
    icon: safeIcon(current ? current.icon : list ? list.icon : page.icon),
  }
}

function write (key, list) {
  try {
    localStorage.setItem(keyFor(key), JSON.stringify(list))
  } catch {
    // no storage: the lists last for this page
  }
}

const strip = ({ url, key, label, detail, icon: svg }) => ({ url, key: isPath(key) ? key : keyOf(url), label, detail: detail || '', icon: svg })

export function pinnedPages () {
  return read(PINNED).map(shown)
}

export function isPinned (url) {
  const key = keyOf(url)
  return read(PINNED).some((page) => page.key === key)
}

function togglePin (page) {
  const pinned = read(PINNED)
  const key = strip(page).key
  const next = pinned.some((item) => item.key === key)
    ? pinned.filter((item) => item.key !== key)
    : [...pinned, strip(page)].slice(-KEEP_PINNED)
  write(PINNED, next)
  document.dispatchEvent(new CustomEvent('baton:pinned'))
  Dispatcher.emit('onPinnedChange', { pinned: next })
}

function voice (page, { unpin = false } = {}) {
  const item = document.createElement('li')
  item.className = 'baton-menu-voice baton-personal-voice'
  const link = document.createElement('a')
  link.className = 'b-nav-item'
  link.href = page.url
  link.title = page.detail ? `${page.label} · ${page.detail}` : page.label
  link.innerHTML = `<span class="b-nav-icon">${safeIcon(page.icon)}</span><span class="b-nav-label"></span>`
  link.querySelector('.b-nav-label').textContent = page.label
  item.append(link)
  if (unpin) {
    const button = document.createElement('button')
    button.type = 'button'
    button.className = 'baton-unpin'
    button.title = t('unpin')
    button.setAttribute('aria-label', `${t('unpin')}: ${page.label}`)
    button.innerHTML = icon('x', 'size-3.5')
    button.addEventListener('click', () => togglePin(page))
    item.append(button)
  }
  return item
}

// a section like the ones of the menu: it opens and closes (closed at first,
// then as the user left it), unless MENU_SECTIONS_ALWAYS_OPEN; in the rail its
// title is an icon, its pages a flyout
function section (key, label, sectionIcon, pages, { alwaysOpen, ...options }) {
  const wrapper = document.createElement('div')
  wrapper.className = 'baton-menu-section'
  const details = document.createElement('details')
  details.className = 'baton-menu-group has-icon'
  details.dataset.batonSection = key
  if (alwaysOpen) details.dataset.batonAlwaysOpen = ''
  details.open = alwaysOpen || sectionOpen(key, false)
  const heading = document.createElement('summary')
  heading.className = 'b-nav-heading baton-rail-item'
  heading.title = label
  heading.innerHTML = `<span class="b-nav-icon">${icon(sectionIcon)}</span><span class="b-nav-label"></span>${alwaysOpen ? '' : icon('chevron-down', 'b-nav-chevron size-3.5')}`
  heading.querySelector('.b-nav-label').textContent = label
  const list = document.createElement('ul')
  list.className = 'b-nav-list'
  const title = document.createElement('li')
  title.className = 'b-nav-flyout-title'
  title.setAttribute('aria-hidden', 'true')
  title.textContent = label
  list.append(title, ...pages.map((page) => voice(page, options)))
  details.append(heading, list)
  wrapper.append(details)
  return wrapper
}

/**
 * Draws the pinned and recent pages in their container. Called by an inline
 * script right after it (admin/base.html), before the menu below is painted,
 * so that the menu does not jump down once the page has loaded; then again by
 * the controller.
 */
export function renderPersonal (container = document.getElementById('baton-personal'), hereKey = keyOf(location.pathname)) {
  if (!container) return
  const alwaysOpen = Boolean(jsonScript('baton-config', {}).menuSectionsAlwaysOpen)
  const pinned = read(PINNED)
  const pinnedKeys = new Set(pinned.map((page) => page.key))
  const recent = read(RECENT)
    .filter((page) => page.key !== hereKey && !pinnedKeys.has(page.key))
    .slice(0, SHOW_RECENT)
    .map(shown)
  container.replaceChildren()
  if (pinned.length) container.append(section('pinned', t('pinned'), 'pin', pinned.map(shown), { alwaysOpen, unpin: true }))
  if (recent.length) container.append(section('recent', t('recent'), 'history', recent, { alwaysOpen }))
  document.dispatchEvent(new CustomEvent('baton:personal-rendered'))
}

controller('personal', (container) => {
  const current = jsonScript('baton-page')
  const here = valid(current) ? current : null

  // this page is the most recent one; if pinned, it takes its current name
  // (an object renamed, the language changed)
  if (here) {
    const page = strip(here)
    write(RECENT, [page, ...read(RECENT).filter((item) => item.key !== page.key)].slice(0, KEEP_RECENT))
    const pinned = read(PINNED)
    if (pinned.some((item) => item.key === page.key)) {
      write(PINNED, pinned.map((item) => (item.key === page.key ? page : item)))
    }
  }

  const buttons = $$('[data-baton-pin]')
  const syncButtons = () => {
    const pinned = here && isPinned(here.url)
    for (const button of buttons) {
      button.hidden = !here
      button.setAttribute('aria-pressed', String(Boolean(pinned)))
      button.title = t(pinned ? 'unpin' : 'pin')
      button.setAttribute('aria-label', button.title)
    }
  }
  for (const button of buttons) {
    button.addEventListener('click', () => { if (here) togglePin(here) })
  }

  const render = () => {
    renderPersonal(container, here ? strip(here).key : keyOf(location.pathname))
    syncButtons()
  }

  document.addEventListener('baton:pinned', render)
  // the other tabs
  window.addEventListener('storage', (event) => {
    if (event.key === keyFor(PINNED) || event.key === keyFor(RECENT)) render()
  })
  render()
})
