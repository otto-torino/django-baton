/**
 * Toasts: short notices in a corner of the page.
 *
 * notify(level, message) is public as Baton.notify; the message is shown as
 * text, never as html. Warnings and errors stay until closed; the others go
 * away after AUTOHIDE ms, not while the pointer or the focus is on them. They
 * sit at the bottom, above the fixed save bar of a change form when there is one
 * (--baton-toast-offset, set by its controller).
 */
import { icon } from './icons'
import { t } from './i18n'

const ICONS = {
  success: 'circle-check',
  error: 'circle-alert',
  danger: 'circle-alert',
  warning: 'triangle-alert',
  info: 'info',
  debug: 'info',
}

// how long a success, info or debug toast stays, in ms
export const AUTOHIDE = 5000

const URGENT = new Set(['error', 'danger', 'warning'])

const TONES = {
  success: 'text-success',
  error: 'text-danger',
  danger: 'text-danger',
  warning: 'text-warning',
  info: 'text-info',
  debug: 'text-fg-muted',
}

function container () {
  let element = document.querySelector('.baton-toast-container')
  if (!element) {
    element = document.createElement('div')
    element.className = 'baton-toast-container pointer-events-none fixed end-4 bottom-[calc(var(--baton-toast-offset,0px)+1rem)] z-50 flex w-[min(24rem,calc(100vw-2rem))] flex-col gap-2'
    element.setAttribute('role', 'region')
    element.setAttribute('aria-label', t('notifications'))
    document.body.append(element)
  }
  return element
}

export function notify (level, message, { timeout } = {}) {
  const tone = level in ICONS ? level : 'info'
  // the class of an error is baton-toast-danger, as in Baton 5
  const variant = tone === 'error' ? 'danger' : tone
  const toast = document.createElement('div')
  toast.className = `baton-toast baton-toast-${variant} pointer-events-auto flex items-start gap-3 rounded-lg border border-line bg-surface p-3 pe-2 text-sm shadow-lg transition-[opacity,translate] duration-200 starting:translate-y-2 starting:opacity-0`
  toast.setAttribute('role', URGENT.has(tone) ? 'alert' : 'status')
  toast.innerHTML = `
    <span class="mt-0.5 ${TONES[tone]}">${icon(ICONS[tone])}</span>
    <div class="baton-toast-content min-w-0 flex-1 py-px"></div>
    <button type="button" class="btn-close b-btn b-btn-ghost b-btn-icon -my-1 size-7 shrink-0" aria-label="${t('close')}">${icon('x', 'size-3.5')}</button>`
  toast.querySelector('.baton-toast-content').textContent = message
  const close = () => {
    toast.classList.add('opacity-0', 'translate-y-2')
    setTimeout(() => toast.remove(), 200)
  }
  toast.querySelector('.btn-close').addEventListener('click', close)
  container().append(toast)
  const delay = timeout ?? (URGENT.has(tone) ? 0 : AUTOHIDE)
  if (delay) {
    // the time starts again when the pointer and the focus leave the toast
    let timer = setTimeout(close, delay)
    const hold = () => clearTimeout(timer)
    const resume = () => {
      if (toast.matches(':hover') || toast.contains(document.activeElement)) return
      clearTimeout(timer)
      timer = setTimeout(close, delay)
    }
    toast.addEventListener('pointerenter', hold)
    toast.addEventListener('focusin', hold)
    toast.addEventListener('pointerleave', resume)
    toast.addEventListener('focusout', () => setTimeout(resume))
  }
  return toast
}

export default notify
