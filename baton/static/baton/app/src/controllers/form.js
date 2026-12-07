/**
 * The change form: tabs, the save bar (unsaved changes, ⌘S), the first error.
 */
import { controller } from '../core/controllers'
import Dispatcher from '../core/dispatcher'
import { $, $$ } from '../core/dom'
import { t } from '../core/i18n'
import { icon } from '../core/icons'

// Tabs (ARIA tabs): the hash keeps the tab across a
// "save and continue"; a tab with errors opens first.
controller('tabs', (container) => {
  const tabs = $$('[role="tab"]', container).filter((tab) => tab.closest('.baton-tabs') === container)
  const panelOf = (tab) => document.getElementById(tab.getAttribute('aria-controls'))

  const select = (tab, { focus = false, updateHash = true } = {}) => {
    for (const other of tabs) {
      const selected = other === tab
      other.setAttribute('aria-selected', String(selected))
      other.tabIndex = selected ? 0 : -1
      const panel = panelOf(other)
      if (panel) panel.hidden = !selected
    }
    if (focus) tab.focus()
    if (updateHash) history.replaceState(history.state, '', `#${tab.dataset.batonTab}`)
    Dispatcher.emit('onTabChanged', { tabId: tab.dataset.batonTab, panel: panelOf(tab) })
  }

  tabs.forEach((tab, index) => {
    tab.addEventListener('click', () => select(tab))
    tab.addEventListener('keydown', (event) => {
      const moves = { ArrowRight: 1, ArrowLeft: -1, Home: -index, End: tabs.length - 1 - index }
      if (!(event.key in moves)) return
      event.preventDefault()
      select(tabs[(index + moves[event.key] + tabs.length) % tabs.length], { focus: true })
    })
  })

  const fromHash = location.hash && tabs.find((tab) => `#${tab.dataset.batonTab}` === location.hash)
  const withErrors = tabs.find((tab) => panelOf(tab)?.hasAttribute('data-errors') || panelOf(tab)?.querySelector('.errorlist, .errors'))
  const initial = withErrors || fromHash
  if (initial) select(initial, { updateHash: Boolean(fromHash && !withErrors) })
  if (fromHash && !withErrors) keepTopFromHash()
  Dispatcher.emit('onTabsReady', { tabs: tabs.map((tab) => tab.dataset.batonTab) }, { sticky: true })
})

// The panel of a tab has the id of its hash: once shown, the browser scrolls
// to it, past the title and the tabs. Back to the top after the load, unless
// the page has moved since that jump (a script of the project, the user).
function keepTopFromHash () {
  let jumpY = null
  const onScroll = () => { if (jumpY === null) jumpY = window.scrollY }
  window.addEventListener('scroll', onScroll, { passive: true })
  const restore = () => requestAnimationFrame(() => {
    window.removeEventListener('scroll', onScroll)
    if (jumpY !== null && Math.abs(window.scrollY - jumpY) < 1) window.scrollTo(0, 0)
  })
  if (document.readyState === 'complete') restore()
  else window.addEventListener('load', restore, { once: true })
}

function snapshot (form) {
  const entries = []
  for (const element of form.elements) {
    if (!element.name || element.type === 'submit' || element.type === 'button' || element.closest('[data-baton-excluded]')) continue
    if (element.name === 'csrfmiddlewaretoken') continue
    if (element.type === 'checkbox' || element.type === 'radio') entries.push(`${element.name}=${element.checked}`)
    else if (element.type === 'file') entries.push(`${element.name}=${element.files?.length || 0}`)
    else if (element.tagName === 'SELECT') entries.push(`${element.name}=${[...element.selectedOptions].map((o) => o.value).join(',')}`)
    else entries.push(`${element.name}=${element.value}`)
  }
  return entries.join('&')
}

// The change form of the page for the scripts of a project, Baton.changeForm:
// whether it has unsaved changes, and a way to another page without the
// warning of the browser, for a project that asked first in its own words.
const current = { isDirty: () => false, leaving: false }

export const changeForm = {
  hasUnsavedChanges () {
    return current.isDirty()
  },
  leave (url) {
    current.leaving = true
    window.location.assign(url)
  },
}

// back from the history (bfcache): the warning again
window.addEventListener('pageshow', () => { current.leaving = false })

// The save bar: shows when the form has unsaved changes, warns before leaving
// them (CONFIRM_UNSAVED_CHANGES), saves with ⌘S / Ctrl+S.
controller('submit-bar', (bar, { config }) => {
  const form = bar.closest('form')
  if (!form) return
  const indicator = $('.baton-unsaved', bar)
  let initial = null
  let submitting = false

  const isDirty = () => initial !== null && snapshot(form) !== initial
  current.isDirty = isDirty
  const update = () => {
    if (indicator) indicator.hidden = !isDirty()
  }

  // after the widgets of Django (SelectFilter, calendar…) have built themselves
  window.addEventListener('load', () => {
    initial = snapshot(form)
    update()
  })
  form.addEventListener('input', update)
  form.addEventListener('change', update)
  document.addEventListener('formset:added', update)
  document.addEventListener('formset:removed', update)
  form.addEventListener('submit', () => { submitting = true })

  if (config.confirmUnsavedChanges) {
    window.addEventListener('beforeunload', (event) => {
      if (!submitting && !current.leaving && isDirty()) event.preventDefault()
    })
  }

  document.addEventListener('keydown', (event) => {
    if (event.key.toLowerCase() !== 's' || !(event.metaKey || event.ctrlKey) || event.altKey) return
    const button = $('input[name="_continue"], button[name="_continue"]', form) || $('input[name="_save"], button[name="_save"]', form)
    if (!button) return
    event.preventDefault()
    button.click()
  })
})

// The summary of the errors: a link shows its field (its tab, its collapsed
// fieldset, its folded inline row) before moving the focus to it.
controller('error-summary', (summary) => {
  summary.addEventListener('click', (event) => {
    const link = event.target.closest('a[data-baton-error-target]')
    const target = link && document.getElementById(link.dataset.batonErrorTarget)
    if (!target) return
    event.preventDefault()
    const panel = target.closest('[role="tabpanel"]')
    if (panel?.hidden) document.querySelector(`[role="tab"][aria-controls="${CSS.escape(panel.id)}"]`)?.click()
    for (let details = target.closest('details'); details; details = details.parentElement?.closest('details')) details.open = true
    const row = target.closest('.inline-related.is-collapsed')
    if (row) row.querySelector('.baton-inline-toggle')?.click()
    const field = target.matches('input, select, textarea, button')
      ? target
      : $('input:not([type="hidden"]), select, textarea', target)
    ;(field || target).focus({ preventScroll: true })
    ;(target.closest('.form-row') || target).scrollIntoView({ block: 'center' })
  })
})

// The fixed save bar lifts the toasts above it, by its height.
controller('submit-bar', (bar) => {
  if (!bar.classList.contains('is-fixed')) return
  const root = document.documentElement
  new ResizeObserver(() => {
    root.style.setProperty('--baton-toast-offset', `${bar.offsetHeight}px`)
  }).observe(bar)
})

// After a failed save, the first field with an error gets the focus.
controller('submit-bar', (bar) => {
  const form = bar.closest('form')
  const first = form && $('.errors input:not([type="hidden"]), .errors select, .errors textarea', form)
  if (!first) return
  requestAnimationFrame(() => {
    first.focus({ preventScroll: true })
    first.closest('.form-row')?.scrollIntoView({ block: 'center' })
  })
})

// The number of words and characters under every textarea, updated while
// writing. Its footer (#<id>_baton_footer) also takes the buttons of the
// field (AI), on its start side; it follows the width of the textarea, also
// when the user widens it (as a maximum: in a field it takes a line of its own).
const footers = new ResizeObserver((entries) => {
  for (const entry of entries) {
    const footer = document.getElementById(`${entry.target.id}_baton_footer`)
    if (footer && entry.target.offsetWidth) footer.style.maxWidth = `${entry.target.offsetWidth}px`
  }
})

function updateCounter (textarea) {
  const counter = document.getElementById(`${textarea.id}_baton_counter`)
  if (!counter) return
  // a dash or another sign alone is not a word; characters are code points
  const words = textarea.value.split(/\s+/).filter((word) => /[\p{L}\p{N}]/u.test(word)).length
  const characters = Array.from(textarea.value).length
  const lang = document.documentElement.lang || undefined
  counter.textContent = `${words.toLocaleString(lang)} ${t(words === 1 ? 'countWord' : 'countWords')} · ` +
    `${characters.toLocaleString(lang)} ${t(characters === 1 ? 'countCharacter' : 'countCharacters')}`
}

// a widget that shows its own control (a rich text editor, a map) hides its
// textarea: with style, the hidden attribute, a class of its own. Its own
// display, not whether it is shown: the textareas of a closed tab are counted
const replaced = (textarea) =>
  textarea.hidden || getComputedStyle(textarea).display === 'none' || textarea.getAttribute('aria-hidden') === 'true'

function addCounters (root) {
  for (const textarea of $$('textarea', root)) {
    // rich text editors hide their textarea, and count by themselves if they want
    if (!textarea.id || replaced(textarea)) continue
    if (!document.getElementById(`${textarea.id}_baton_footer`)) {
      const footer = document.createElement('div')
      footer.id = `${textarea.id}_baton_footer`
      footer.className = 'baton-field-footer'
      const counter = document.createElement('div')
      counter.id = `${textarea.id}_baton_counter`
      counter.className = 'baton-textarea-counter'
      footer.append(counter)
      textarea.after(footer)
    }
    updateCounter(textarea)
    footers.observe(textarea)
  }
}

controller('submit-bar', (bar) => {
  const form = bar.closest('form')
  if (!form) return
  // the empty forms of the inlines too: their new rows clone the counter
  addCounters(form)
  // the rich text editors (TinyMCE…) hide their textarea after Baton has
  // counted it: their counter goes, they count by themselves if they want
  window.addEventListener('load', () => {
    for (const counter of $$('.baton-textarea-counter', form)) {
      const textarea = document.getElementById(counter.id.replace(/_baton_counter$/, ''))
      if (textarea && !replaced(textarea)) continue
      const footer = counter.parentElement
      counter.remove()
      // nothing else in it (the AI buttons): the footer goes too
      if (footer?.classList.contains('baton-field-footer') && !footer.children.length) footer.remove()
    }
  })
  form.addEventListener('input', (event) => {
    if (event.target instanceof HTMLTextAreaElement) updateCounter(event.target)
  })
  document.addEventListener('formset:added', (event) => addCounters(event.target))
})

// The autocomplete fields of Django (select2) have no accessible name: their
// combobox takes the label of the field, then its value.
function nameAutocompletes (root) {
  for (const select of $$('select.admin-autocomplete', root)) {
    const label = select.labels?.[0]
    const selection = select.nextElementSibling?.querySelector('.select2-selection')
    if (!label || !selection) continue
    if (!label.id) label.id = `${select.id}_label`
    const rendered = selection.querySelector('.select2-selection__rendered')
    if (rendered?.id) rendered.setAttribute('aria-labelledby', label.id)
    selection.setAttribute('aria-labelledby', [label.id, rendered?.id].filter(Boolean).join(' '))
  }
}

controller('submit-bar', (bar) => {
  const form = bar.closest('form')
  if (!form) return
  // select2 starts after Baton, on jQuery's ready, and on formset:added
  window.addEventListener('load', () => nameAutocompletes(form))
  document.addEventListener('formset:added', (event) => setTimeout(() => nameAutocompletes(event.target)))
})

// A preview of the images already uploaded (ENABLE_IMAGES_PREVIEW).
const IMAGE = /\.(jpe?g|png|gif|webp|avif|svg|bmp|tiff?)$/i

controller('submit-bar', (bar, { config }) => {
  const form = bar.closest('form')
  if (!form || !config.enableImagesPreview) return
  for (const upload of $$('.file-upload', form)) {
    // the AI image input shows its own preview, to set the subject
    if (upload.querySelector('[data-baton-subject-preview]')) continue
    const link = upload.querySelector('a[href]')
    if (!link || !IMAGE.test(link.getAttribute('href').split('?')[0])) continue
    const image = new Image()
    image.className = 'baton-image-preview'
    image.alt = ''
    image.loading = 'lazy'
    if (config.imagePreviewWidth) image.style.maxWidth = `${config.imagePreviewWidth}px`
    // not an image after all: no preview
    image.addEventListener('error', () => image.replaceWith())
    image.src = link.href
    upload.prepend(image)
  }
})

// While files upload, an overlay says so (SHOW_MULTIPART_UPLOADING).
controller('submit-bar', (bar, { config }) => {
  const form = bar.closest('form')
  if (!form || !config.showMultipartUploading || form.enctype !== 'multipart/form-data') return
  form.addEventListener('submit', () => {
    if (!$$('input[type="file"]', form).some((input) => input.files?.length)) return
    const overlay = document.createElement('div')
    overlay.className = 'baton-upload-overlay'
    overlay.setAttribute('role', 'status')
    overlay.innerHTML = `<div class="b-panel flex items-center gap-3 px-5 py-4">${icon('loader-circle', 'size-5 animate-spin text-accent')}<span></span></div>`
    overlay.querySelector('span').textContent = t('uploading')
    document.body.append(overlay)
  })
})
