import $ from 'jquery'
import bootstrap from 'bootstrap/dist/js/bootstrap.bundle'
import Translator from './i18n'

const Messages = {
  /** Milliseconds a success, info or debug toast stays; warnings and errors stay until dismissed. */
  autohideDelay: 5000,
  /** Move the enabled message levels into dismissible toasts. */
  init: function (opts) {
    this.t = new Translator($('html').attr('lang'))
    if (opts.messagesToasts) {
      const toasts = []
      $('.messagelist > li').each((_, el) => {
        // Django's extra_tags can add classes before or after the severity.
        const tags = (el.getAttribute('class') || '').split(/\s+/)
        const level = tags.find((tag) => Object.prototype.hasOwnProperty.call(this.levelsMap, tag)) || 'info'
        if (opts.messagesToasts === true ||
            (Array.isArray(opts.messagesToasts) && opts.messagesToasts.includes(level))) {
          toasts.push(this.createToast(level, $(el).html()))
          $(el).remove()
        }
      })
      if (toasts.length) {
        let container = $('.baton-toast-container').first()
        if (!container.length) {
          container = $('<div />', { class: 'toast-container baton-toast-container' }).appendTo(document.body)
        }
        container.append(toasts)
      }
      $('.messagelist').filter((_, el) => !el.children.length).remove()
    }

    document.querySelectorAll('.toast').forEach((el) => this.show(el))
  },
  /**
   * Baton's toasts carry their own autohide in data-bs-* attributes, which an
   * explicit config would override; any other toast of the page stays until dismissed.
   */
  show (el) {
    const config = el.classList.contains('baton-toast') ? {} : { autohide: false }
    bootstrap.Toast.getOrCreateInstance(el, config).show()
  },
  /**
   * A toast for a message that comes after the page has loaded, as the
   * outcome of a request: the same as the ones of the admin messages.
   * Returns its element, so that the caller can dismiss it.
   */
  notify (level, message) {
    let container = document.querySelector('.baton-toast-container')
    if (!container) {
      container = document.createElement('div')
      container.className = 'toast-container baton-toast-container'
      document.body.append(container)
    }
    const toast = this.createToast(level, '')
    toast.find('.baton-toast-content').text(message)
    container.append(toast[0])
    this.show(toast[0])
    return toast[0]
  },
  levelsMap: {
    debug: { variant: 'secondary', icon: 'bug_report' },
    info: { variant: 'info', icon: 'info' },
    success: { variant: 'success', icon: 'check_circle' },
    warning: { variant: 'warning', icon: 'warning' },
    error: { variant: 'danger', icon: 'error' },
  },
  createToast (level, content) {
    if (!this.t) this.t = new Translator($('html').attr('lang'))
    const appearance = this.levelsMap[level] || this.levelsMap.info
    const urgent = level === 'error' || level === 'warning'
    const toast = $('<div />', {
      class: 'toast baton-toast baton-toast-' + appearance.variant,
      role: urgent ? 'alert' : 'status',
      'aria-live': urgent ? 'assertive' : 'polite',
      'aria-atomic': 'true',
      // Bootstrap pauses the timer while the pointer or the focus is on the toast.
      'data-bs-autohide': String(!urgent),
      'data-bs-delay': this.autohideDelay,
    })
    const body = $('<div />', { class: 'toast-body' }).appendTo(toast)
    $('<i />', { class: 'material-symbols-outlined baton-toast-icon', 'aria-hidden': 'true' })
      .text(appearance.icon).appendTo(body)
    // Preserve the markup Django already rendered, including admin object links.
    $('<div />', { class: 'baton-toast-content' }).html(content).appendTo(body)
    $('<button />', {
      type: 'button',
      class: 'btn-close',
      'data-bs-dismiss': 'toast',
      'aria-label': this.t.get('close'),
    }).appendTo(toast)
    toast[0].addEventListener('hidden.bs.toast', () => {
      const container = toast[0].closest('.baton-toast-container')
      bootstrap.Toast.getInstance(toast[0])?.dispose()
      toast.remove()
      if (container && !container.children.length) container.remove()
    }, { once: true })
    return toast
  },
}

export default Messages
