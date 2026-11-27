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
const root = document.documentElement
const wide = window.matchMedia('(min-width: 64rem)')

const isCollapsed = () => root.dataset.sidebar === 'collapsed'

controller('sidebar', (sidebar) => {
  const toggle = $('[data-baton-sidebar-toggle]', sidebar)
  const groups = $$('details.baton-menu-group', sidebar)
  const branches = $$('details.baton-menu-branch', sidebar)
  // the open state of the expanded sidebar, restored when it expands again
  const expandedState = new Map([...groups, ...branches].map((details) => [details, details.open]))

  const syncRail = () => {
    const rail = isCollapsed() && wide.matches
    if (rail) {
      // in the rail every group shows its icons, and no flyout is open
      groups.forEach((details) => { details.open = true })
      branches.forEach((details) => { details.open = false })
    } else {
      expandedState.forEach((open, details) => { details.open = open })
    }
    if (toggle) {
      toggle.setAttribute('aria-expanded', String(!isCollapsed()))
      const label = isCollapsed() ? t('expandSidebar') : t('collapseSidebar')
      toggle.title = label
      $('.b-nav-label', toggle).textContent = label
    }
  }

  toggle?.addEventListener('click', () => {
    if (!isCollapsed()) expandedState.forEach((_, details) => expandedState.set(details, details.open))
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

  // in the rail, one flyout at a time, closed by a click elsewhere or Escape
  branches.forEach((details) => details.addEventListener('toggle', () => {
    if (!(isCollapsed() && wide.matches)) {
      expandedState.set(details, details.open)
      return
    }
    if (details.open) branches.forEach((other) => { if (other !== details) other.open = false })
  }))
  document.addEventListener('click', (event) => {
    if (isCollapsed() && wide.matches && !event.target.closest('.baton-menu-branch')) {
      branches.forEach((details) => { details.open = false })
    }
  })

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
    if (isCollapsed()) branches.forEach((details) => { details.open = false })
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
