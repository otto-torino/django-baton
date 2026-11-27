/** Small DOM helpers: Baton has no jQuery. */

export const $ = (selector, root = document) => root.querySelector(selector)
export const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector))

/** addEventListener, delegated when a selector is given; returns the remover. */
export function on (target, type, selectorOrHandler, maybeHandler) {
  const delegated = typeof selectorOrHandler === 'string'
  const handler = delegated
    ? (event) => {
        const match = event.target.closest?.(selectorOrHandler)
        if (match && target.contains(match)) maybeHandler.call(match, event, match)
      }
    : selectorOrHandler
  target.addEventListener(type, handler)
  return () => target.removeEventListener(type, handler)
}

/** Parse an html string into a single element (the markup is Baton's own). */
export function html (markup) {
  const template = document.createElement('template')
  template.innerHTML = markup.trim()
  return template.content.firstElementChild
}

const ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }

/** Escape text before interpolating it into markup. */
export function escape (value) {
  return String(value ?? '').replace(/[&<>"']/g, (char) => ESCAPES[char])
}

/** The json_script content with the given id, or the fallback. */
export function jsonScript (id, fallback = null) {
  const element = document.getElementById(id)
  if (!element) return fallback
  try {
    return JSON.parse(element.textContent)
  } catch {
    return fallback
  }
}

export function debounce (fn, wait = 150) {
  let timer
  return (...args) => {
    clearTimeout(timer)
    timer = setTimeout(() => fn(...args), wait)
  }
}
