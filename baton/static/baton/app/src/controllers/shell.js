/**
 * The shell: the sidebar (collapse to a rail, drawer on small screens) and the
 * user menu (theme choice).
 */
import { controller } from '../core/controllers'
import Dispatcher from '../core/dispatcher'
import { $, $$, on } from '../core/dom'
import { t } from '../core/i18n'
import theme from '../core/theme'

const KEY = 'baton-sidebar'
const SECTIONS = 'baton-sections'
const root = document.documentElement
const wide = window.matchMedia('(min-width: 64rem)')

const isCollapsed = () => root.dataset.sidebar === 'collapsed'
const inRail = () => isCollapsed() && wide.matches

// the sections the user opened or closed, by key
function readSections () {
  try {
    return JSON.parse(localStorage.getItem(SECTIONS)) || {}
  } catch {
    return {}
  }
}

export function sectionOpen (key, fallback) {
  const saved = readSections()
  return Object.hasOwn(saved, key) ? Boolean(saved[key]) : fallback
}

function rememberSection (key, open) {
  try {
    localStorage.setItem(SECTIONS, JSON.stringify({ ...readSections(), [key]: open }))
  } catch {
    // storage unavailable: the choice lasts for this page
  }
}

controller('sidebar', (sidebar) => {
  const toggle = $('[data-baton-sidebar-toggle]', sidebar)
  // looked up each time: the pinned and recent sections are drawn by JS
  const groups = () => $$('details.baton-menu-group', sidebar)
  const branches = () => $$('details.baton-menu-branch', sidebar)

  // the choices of the user, but the section of the current page stays open
  for (const details of groups()) {
    const key = details.dataset.batonSection
    if (key && !details.querySelector('[aria-current="page"]')) details.open = sectionOpen(key, details.open)
  }

  const syncRail = () => {
    if (inRail()) {
      // in the rail every group shows its icons, and no flyout is open; the
      // state of the expanded sidebar waits on the element
      for (const details of [...groups(), ...branches()]) {
        if (!('batonExpanded' in details.dataset)) details.dataset.batonExpanded = String(details.open)
      }
      groups().forEach((details) => { details.open = true })
      branches().forEach((details) => { details.open = false })
    } else {
      for (const details of [...groups(), ...branches()]) {
        if (!('batonExpanded' in details.dataset)) continue
        details.open = details.dataset.batonExpanded === 'true'
        delete details.dataset.batonExpanded
      }
    }
    if (toggle) {
      toggle.setAttribute('aria-expanded', String(!isCollapsed()))
      const label = isCollapsed() ? t('expandSidebar') : t('collapseSidebar')
      toggle.title = label
      $('.b-nav-label', toggle).textContent = label
    }
  }

  toggle?.addEventListener('click', () => {
    if (isCollapsed()) delete root.dataset.sidebar
    else root.dataset.sidebar = 'collapsed'
    try {
      localStorage.setItem(KEY, isCollapsed() ? 'collapsed' : 'expanded')
    } catch {
      // storage unavailable: the choice lasts for this page
    }
    syncRail()
    Dispatcher.emit('onSidebarToggle', { collapsed: isCollapsed() })
  })

  // a flyout of the rail is fixed (the rail scrolls, and would clip it): next
  // to its voice, up from the bottom of the window if it would not fit
  const GAP = 8
  const place = (details) => {
    const panel = $(':scope > .b-nav-children', details)
    const summary = $(':scope > summary', details)
    if (!panel || !summary) return
    const beside = (details.parentElement.closest('.b-nav-children') || sidebar).getBoundingClientRect()
    const rtl = getComputedStyle(sidebar).direction === 'rtl'
    details.style.setProperty('--baton-flyout-start', `${rtl ? window.innerWidth - beside.left : beside.right}px`)
    const top = summary.getBoundingClientRect().top
    const bottom = window.innerHeight - GAP - panel.offsetHeight
    details.style.setProperty('--baton-flyout-top', `${Math.max(GAP, Math.min(top, bottom))}px`)
  }
  const rail = $('.baton-sidebar-scroll', sidebar)
  // follows its voice; closed when the rail scrolls the voice out of sight
  const placeOpen = () => {
    if (!inRail()) return
    const seen = rail?.getBoundingClientRect()
    for (const details of branches().filter((branch) => branch.open)) {
      const voice = $(':scope > summary', details)?.getBoundingClientRect()
      if (seen && voice && (voice.bottom <= seen.top || voice.top >= seen.bottom)) details.open = false
      else place(details)
    }
  }
  rail?.addEventListener('scroll', placeOpen, { passive: true })
  window.addEventListener('scroll', placeOpen, { passive: true })
  window.addEventListener('resize', placeOpen)

  // toggle does not bubble: listened to in the capture phase
  sidebar.addEventListener('toggle', (event) => {
    const details = event.target
    if (!(details instanceof HTMLDetailsElement) || inRail()) {
      // in the rail, one flyout at a time (with the ones it is in)
      if (details.classList?.contains('baton-menu-branch') && details.open) {
        branches().forEach((other) => { if (!other.contains(details)) other.open = false })
        place(details)
      }
      return
    }
    if (details.dataset.batonSection) rememberSection(details.dataset.batonSection, details.open)
  }, true)
  // a click elsewhere closes the flyouts of the rail
  document.addEventListener('click', (event) => {
    if (inRail() && !event.target.closest('.baton-menu-branch')) {
      branches().forEach((details) => { details.open = false })
    }
  })
  // the pinned and recent sections, drawn again, follow the rail too
  document.addEventListener('baton:personal-rendered', syncRail)

  // the drawer below lg
  const openDrawer = () => {
    root.dataset.sidebarMobile = 'open'
    $('.b-nav-item', sidebar)?.focus()
  }
  const closeDrawer = () => {
    delete root.dataset.sidebarMobile
  }
  on(document, 'click', '[data-baton-sidebar-open]', openDrawer)
  on(document, 'click', '[data-baton-sidebar-close]', closeDrawer)
  document.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape') return
    if (root.dataset.sidebarMobile) closeDrawer()
    if (isCollapsed()) branches().forEach((details) => { details.open = false })
  })
  wide.addEventListener('change', () => {
    closeDrawer()
    syncRail()
  })

  syncRail()
  Dispatcher.emit('onMenuReady', undefined, { sticky: true })
})

controller('user-menu', (menu) => {
  const choices = $$('[data-baton-theme]', menu)
  const sync = () => choices.forEach((choice) => {
    choice.setAttribute('aria-checked', String(choice.dataset.batonTheme === theme.getPreference()))
  })
  choices.forEach((choice) => choice.addEventListener('click', () => {
    theme.setPreference(choice.dataset.batonTheme)
    sync()
  }))
  sync()
})
