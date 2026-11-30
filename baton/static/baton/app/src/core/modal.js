/**
 * Baton.Modal: a dialog for the scripts of a project and for Baton's own tools.
 *
 * Built on a native <dialog> opened with showModal() (focus trap, Escape, the
 * top layer), with the look of Primer's Overlay: a header with the title, the
 * subtitle and a close button, the body, an optional footer with an action.
 *
 *   const modal = new Baton.Modal({ title, content, actionBtnLabel, actionBtnCb })
 *   modal.open()
 *
 * Options: title, subtitle (text or an Element), content (an html string or an
 * Element, the caller's), url (its html is fetched into the body), hideFooter,
 * showBackBtn, backBtnCb, actionBtnLabel, actionBtnCb, onUrlLoaded(modal),
 * size ('sm' | 'md' | 'lg' | 'xl'), onClose(modal).
 * update(options) changes some of them: the body is replaced only when the
 * options carry a new content or url.
 */
import { mount } from './controllers'
import { icon } from './icons'
import { t } from './i18n'

const SIZES = ['sm', 'md', 'lg', 'xl']
let counter = 0

const noop = () => {}

function setText (element, value) {
  if (value instanceof Node) element.replaceChildren(value)
  else element.textContent = value ?? ''
}

export default class Modal {
  constructor (options = {}) {
    this.options = {
      title: '',
      subtitle: '',
      hideFooter: false,
      showBackBtn: false,
      backBtnCb: noop,
      actionBtnLabel: t('save'),
      actionBtnCb: null,
      onUrlLoaded: noop,
      size: 'lg',
      onClose: noop,
    }
    this.isOpen = false
    this.create()
    this.update(options)
  }

  create () {
    const id = `baton-modal-${++counter}`
    const dialog = document.createElement('dialog')
    dialog.className = 'baton-modal'
    dialog.id = id
    dialog.setAttribute('aria-labelledby', `${id}-title`)
    dialog.innerHTML = `
      <div class="baton-modal-header">
        <button type="button" class="baton-modal-back b-btn b-btn-ghost b-btn-icon b-btn-sm" aria-label="${t('back')}" hidden>${icon('chevron-left')}</button>
        <div class="min-w-0 flex-1">
          <h2 class="baton-modal-title" id="${id}-title"></h2>
          <p class="baton-modal-subtitle" hidden></p>
        </div>
        <button type="button" class="baton-modal-close b-btn b-btn-ghost b-btn-icon b-btn-sm" aria-label="${t('close')}">${icon('x')}</button>
      </div>
      <div class="baton-modal-body"></div>
      <div class="baton-modal-footer">
        <button type="button" class="baton-modal-cancel b-btn">${t('close')}</button>
        <button type="button" class="baton-modal-action b-btn b-btn-primary"></button>
      </div>`
    this.element = dialog
    this.body = dialog.querySelector('.baton-modal-body')
    this.actionButton = dialog.querySelector('.baton-modal-action')

    // one listener each, reading the current options: update() adds none
    dialog.querySelector('.baton-modal-close').addEventListener('click', () => this.close())
    dialog.querySelector('.baton-modal-cancel').addEventListener('click', () => this.close())
    dialog.querySelector('.baton-modal-back').addEventListener('click', (event) => this.options.backBtnCb?.(event, this))
    this.actionButton.addEventListener('click', (event) => this.options.actionBtnCb?.(event, this))
    // a click on the backdrop lands on the dialog element itself
    dialog.addEventListener('click', (event) => {
      if (event.target === dialog) this.close()
    })
    // Escape closes the dialog by itself
    dialog.addEventListener('close', () => this.closed())
  }

  update (options = {}) {
    Object.assign(this.options, options)
    if (!this.element) return this
    const { element, options: o } = this

    for (const size of SIZES) element.classList.remove(`baton-modal-${size}`)
    element.classList.add(`baton-modal-${SIZES.includes(o.size) ? o.size : 'lg'}`)

    setText(element.querySelector('.baton-modal-title'), o.title)
    const subtitle = element.querySelector('.baton-modal-subtitle')
    setText(subtitle, o.subtitle)
    subtitle.hidden = !o.subtitle

    element.querySelector('.baton-modal-back').hidden = !o.showBackBtn
    element.querySelector('.baton-modal-footer').hidden = Boolean(o.hideFooter)
    this.actionButton.hidden = !o.actionBtnCb
    this.actionButton.textContent = o.actionBtnLabel ?? ''

    if ('url' in options && options.url) this.load(options.url)
    else if ('content' in options) this.setContent(options.content)
    return this
  }

  setContent (content) {
    if (content === undefined || content === null) {
      this.body.replaceChildren()
    } else if (content instanceof Node) {
      this.body.replaceChildren(content)
    } else if (content.jquery) {
      this.body.replaceChildren(...content.toArray())
    } else {
      // the caller's html
      this.body.innerHTML = String(content)
    }
    mount(this.body)
  }

  async load (url) {
    this.body.replaceChildren()
    this.body.setAttribute('aria-busy', 'true')
    this.body.innerHTML = `<div class="baton-modal-loading">${icon('loader-circle', 'size-5 animate-spin')}<span></span></div>`
    this.body.querySelector('span').textContent = t('loading')
    try {
      const response = await fetch(url, { credentials: 'same-origin', headers: { 'X-Requested-With': 'XMLHttpRequest' } })
      if (!response.ok) throw new Error(response.statusText)
      const markup = await response.text()
      if (!this.element) return
      this.setContent(markup)
      this.options.onUrlLoaded?.(this)
    } catch {
      if (!this.element) return
      this.body.replaceChildren()
      const error = document.createElement('p')
      error.className = 'baton-modal-error'
      error.textContent = t('error')
      this.body.append(error)
    } finally {
      this.body?.removeAttribute('aria-busy')
    }
  }

  open () {
    if (this.isOpen || !this.element) return this
    if (!this.element.isConnected) document.body.append(this.element)
    this.element.showModal()
    this.isOpen = true
    // the first field of the body, rather than the close button
    const field = this.body.querySelector('[autofocus]') || this.body.querySelector('input:not([type="hidden"]), select, textarea')
    field?.focus()
    return this
  }

  close () {
    if (!this.isOpen || !this.element) return this
    this.element.close()
    this.closed()
    return this
  }

  closed () {
    if (!this.isOpen) return
    this.isOpen = false
    this.options.onClose?.(this)
  }

  toggle () {
    return this.isOpen ? this.close() : this.open()
  }

  destroy () {
    if (!this.element) return
    this.isOpen = false
    if (this.element.open) this.element.close()
    this.element.remove()
    this.element = null
    this.body = null
    this.actionButton = null
  }
}
