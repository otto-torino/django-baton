/**
 * Pinned and recent pages, on top of the sidebar.
 *
 * A changelist or a change form describes itself in json_script#baton-page
 * (url, label, detail, icon). Visiting it adds it to the recent pages; its
 * pin button ([data-baton-pin], next to the title) pins it. Both lists live
 * in the browser (localStorage), and the other tabs follow the changes.
 */
import { controller } from '../core/controllers'
import Dispatcher from '../core/dispatcher'
import { $$, jsonScript } from '../core/dom'
import { t } from '../core/i18n'
import { icon } from '../core/icons'
import { sectionOpen } from './shell'

const PINNED = 'baton-pinned'
const RECENT = 'baton-recent'
const KEEP_RECENT = 12
const SHOW_RECENT = 5
const KEEP_PINNED = 30

// the icons come back from storage, which anything on the page could write:
// only the svg markup of baton_icon is put back as html
const SAFE_ICON = /^<svg class="b-icon[\w -]*" viewBox="0 0 24 24" aria-hidden="true">(\s*<(path|circle|rect|line|polyline|polygon|ellipse)(\s+[a-z-]+="[^"<>]*")*\s*\/>)*\s*<\/svg>$/

const valid = (page) => page && typeof page.url === 'string' && page.url.startsWith('/') && !page.url.startsWith('//') && typeof page.label === 'string'
const safeIcon = (svg) => (typeof svg === 'string' && SAFE_ICON.test(svg) ? svg : icon('file-text'))

function read (key) {
  try {
    const list = JSON.parse(localStorage.getItem(key))
    return Array.isArray(list) ? list.filter(valid) : []
  } catch {
    return []
  }
}

function write (key, list) {
  try {
    localStorage.setItem(key, JSON.stringify(list))
  } catch {
    // no storage: the lists last for this page
  }
}

const strip = ({ url, label, detail, icon: svg }) => ({ url, label, detail: detail || '', icon: svg })

export function pinnedPages () {
  return read(PINNED).map((page) => ({ ...page, icon: safeIcon(page.icon) }))
}

export function isPinned (url) {
  return read(PINNED).some((page) => page.url === url)
}

function togglePin (page) {
  const pinned = read(PINNED)
  const next = pinned.some((item) => item.url === page.url)
    ? pinned.filter((item) => item.url !== page.url)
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
// then as the user left it), unless MENU_SECTIONS_ALWAYS_OPEN
function section (key, label, pages, { alwaysOpen, ...options }) {
  const wrapper = document.createElement('div')
  wrapper.className = 'baton-menu-section'
  const heading = document.createElement(alwaysOpen ? 'h2' : 'summary')
  heading.className = 'b-nav-heading'
  heading.title = label
  heading.innerHTML = `<span class="b-nav-label"></span>${alwaysOpen ? '' : icon('chevron-down', 'b-nav-chevron size-3.5')}`
  heading.firstChild.textContent = label
  const list = document.createElement('ul')
  list.className = 'b-nav-list'
  list.append(...pages.map((page) => voice(page, options)))
  if (alwaysOpen) {
    wrapper.append(heading, list)
  } else {
    const details = document.createElement('details')
    details.className = 'baton-menu-group'
    details.dataset.batonSection = key
    details.open = sectionOpen(key, false)
    details.append(heading, list)
    wrapper.append(details)
  }
  return wrapper
}

controller('personal', (container, { config }) => {
  const alwaysOpen = Boolean(config.menuSectionsAlwaysOpen)
  const current = jsonScript('baton-page')
  const here = valid(current) ? current : null

  // this page is the most recent one
  if (here) {
    write(RECENT, [strip(here), ...read(RECENT).filter((page) => page.url !== here.url)].slice(0, KEEP_RECENT))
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
    const pinned = read(PINNED)
    const pinnedUrls = new Set(pinned.map((page) => page.url))
    const recent = read(RECENT)
      .filter((page) => page.url !== here?.url && !pinnedUrls.has(page.url))
      .slice(0, SHOW_RECENT)
    container.replaceChildren()
    if (pinned.length) container.append(section('pinned', t('pinned'), pinned, { alwaysOpen, unpin: true }))
    if (recent.length) container.append(section('recent', t('recent'), recent, { alwaysOpen }))
    syncButtons()
    document.dispatchEvent(new CustomEvent('baton:personal-rendered'))
  }

  document.addEventListener('baton:pinned', render)
  // the other tabs
  window.addEventListener('storage', (event) => {
    if (event.key === PINNED || event.key === RECENT) render()
  })
  render()
})
