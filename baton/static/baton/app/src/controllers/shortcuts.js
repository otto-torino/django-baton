/**
 * The keyboard shortcuts of the admin, in a dialog opened with "?" (where no
 * field has the focus) or from the command palette.
 */
import { t } from '../core/i18n'
import Modal from '../core/modal'

export const isMac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent)
const mod = isMac ? '⌘' : 'Ctrl'

export const typing = (target) => target instanceof HTMLElement &&
  (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName))

// [keys, description]: each key a <kbd>, keys joined by a space ("Ctrl K")
function groups () {
  return [
    [t('shortcutsEverywhere'), [
      [[mod, 'K'], t('shortcutPalette')],
      [['/'], t('shortcutSearch')],
      [['?'], t('shortcutHelp')],
      [['Esc'], t('shortcutClose')],
    ]],
    [t('shortcutsPalette'), [
      [['↑', '↓'], t('shortcutMove')],
      [['↵'], t('shortcutOpen')],
    ]],
    [t('shortcutsForms'), [
      [[mod, 'S'], t('shortcutSave')],
      [['←', '→'], t('shortcutTabs')],
      [[`${mod} + ${t('shortcutClick')}`], t('shortcutSpelling')],
    ]],
  ]
}

function content () {
  const root = document.createElement('div')
  root.className = 'baton-shortcuts'
  for (const [title, rows] of groups()) {
    const section = document.createElement('section')
    const heading = document.createElement('h3')
    heading.textContent = title
    const list = document.createElement('dl')
    for (const [keys, description] of rows) {
      const row = document.createElement('div')
      const term = document.createElement('dt')
      for (const key of keys) {
        const kbd = document.createElement('kbd')
        kbd.className = 'b-kbd'
        kbd.textContent = key
        term.append(kbd)
      }
      const detail = document.createElement('dd')
      detail.textContent = description
      row.append(term, detail)
      list.append(row)
    }
    section.append(heading, list)
    root.append(section)
  }
  return root
}

let modal = null

export function openShortcuts () {
  if (!modal) modal = new Modal({ title: t('shortcutsTitle'), content: content(), hideFooter: true, size: 'md' })
  modal.open()
}

document.addEventListener('keydown', (event) => {
  if (event.key !== '?' || event.metaKey || event.ctrlKey || event.altKey || typing(event.target)) return
  if (document.querySelector('dialog[open]')) return
  event.preventDefault()
  openShortcuts()
})
