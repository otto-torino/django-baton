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
  const rail = $('.baton-sidebar-scroll', sidebar)
  // looked up each time: the pinned and recent sections are drawn by JS
  const groups = () => $$('details.baton-menu-group', sidebar)
  // what opens beside the rail: the titled sections, and the voices with
  // children that are not in one; the voices in a flyout open inside it
  const flyouts = () => $$('summary.baton-rail-item', sidebar).map((summary) => summary.parentElement)
  const alwaysOpen = (details) => 'batonAlwaysOpen' in details.dataset

  // the choices of the user, but the section of the current page stays open
  for (const details of groups()) {
    const key = details.dataset.batonSection
    if (key && !alwaysOpen(details) && !details.querySelector('[aria-current="page"]')) details.open = sectionOpen(key, details.open)
  }

  const syncRail = () => {
    if (inRail()) {
      // in the rail no flyout is open; the state of the expanded sidebar
      // waits on the element
      for (const details of flyouts()) {
        if (!('batonExpanded' in details.dataset)) details.dataset.batonExpanded = String(details.open)
        details.open = false
      }
    } else {
      for (const details of flyouts()) {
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

  // a section always open does not close in the expanded sidebar (in the
  // rail it is a flyout like the others)
  sidebar.addEventListener('click', (event) => {
    const summary = event.target.closest('summary')
    if (summary && !inRail() && alwaysOpen(summary.parentElement)) event.preventDefault()
  })

  // a flyout is fixed (the rail scrolls, and would clip it): next to its
  // icon, up from the bottom of the window if it would not fit, never under
  // the header (its height is at most the window below the header)
  const GAP = 8
  const place = (details) => {
    const panel = $(':scope > ul', details)
    const summary = $(':scope > summary', details)
    if (!panel || !summary) return
    const edge = sidebar.getBoundingClientRect()
    const rtl = getComputedStyle(sidebar).direction === 'rtl'
    details.style.setProperty('--baton-flyout-start', `${rtl ? window.innerWidth - edge.left : edge.right}px`)
    const top = summary.getBoundingClientRect().top
    const bottom = window.innerHeight - GAP - panel.offsetHeight
    details.style.setProperty('--baton-flyout-top', `${Math.max(Math.max(edge.top, 0) + GAP, Math.min(top, bottom))}px`)
  }
  // follows its icon; closed when the rail scrolls the icon out of sight
  const placeOpen = () => {
    if (!inRail()) return
    const seen = rail?.getBoundingClientRect()
    for (const details of flyouts().filter((flyout) => flyout.open)) {
      const icon = $(':scope > summary', details).getBoundingClientRect()
      if (seen && (icon.bottom <= seen.top || icon.top >= seen.bottom)) details.open = false
      else place(details)
    }
  }
  rail?.addEventListener('scroll', placeOpen, { passive: true })
  window.addEventListener('scroll', placeOpen, { passive: true })
  window.addEventListener('resize', placeOpen)

  // toggle does not bubble: listened to in the capture phase
  sidebar.addEventListener('toggle', (event) => {
    const details = event.target
    if (!(details instanceof HTMLDetailsElement)) return
    if (inRail()) {
      if (details.open && flyouts().includes(details)) {
        // one flyout at a time
        flyouts().forEach((other) => { if (other !== details) other.open = false })
        place(details)
      } else {
        // a voice opened or closed inside a flyout: it may not fit any more
        const flyout = details.parentElement.closest('details:has(> summary.baton-rail-item)')
        if (flyout?.open) place(flyout)
      }
      return
    }
    if (details.dataset.batonSection && !alwaysOpen(details)) rememberSection(details.dataset.batonSection, details.open)
  }, true)
  // a click elsewhere closes the flyouts of the rail
  document.addEventListener('click', (event) => {
    if (!inRail()) return
    const inside = event.target.closest('details')
    flyouts().forEach((details) => { if (!details.contains(inside)) details.open = false })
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
    if (inRail()) flyouts().forEach((details) => { details.open = false })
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
