/**
 * The messages of Django: banners above the title, or toasts for the levels
 * of MESSAGES_TOASTS (true for all of them, or a list such as ["error"]).
 */
import { controller } from '../core/controllers'
import { notify } from '../core/toasts'

const LEVELS = ['debug', 'info', 'success', 'warning', 'error']

controller('messages', (list, { config }) => {
  const setting = config.messagesToasts
  if (!setting) return
  const toasted = setting === true ? LEVELS : [].concat(setting)
  for (const item of [...list.children]) {
    const level = LEVELS.find((name) => item.classList.contains(name)) || 'info'
    if (!toasted.includes(level)) continue
    notify(level, item.textContent.trim())
    item.replaceWith()
  }
  if (!list.children.length) list.replaceWith()
})
