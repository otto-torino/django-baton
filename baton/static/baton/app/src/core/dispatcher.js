/**
 * Event bus for Baton's lifecycle events (onReady, onMenuReady, onTabChanged…).
 *
 * Same interface as the js-event-dispatcher Baton used before: register(name,
 * callback) and emit(name, data). A callback registered for an event that has
 * already been emitted with `sticky` (the one-off lifecycle events) runs right
 * away, so the order of the scripts of a project does not matter.
 */
const listeners = new Map()
const fired = new Map()

const Dispatcher = {
  register (name, callback) {
    if (!listeners.has(name)) listeners.set(name, new Set())
    listeners.get(name).add(callback)
    if (fired.has(name)) callback(fired.get(name))
    return () => listeners.get(name).delete(callback)
  },

  unregister (name, callback) {
    listeners.get(name)?.delete(callback)
  },

  emit (name, data, { sticky = false } = {}) {
    if (sticky) fired.set(name, data)
    for (const callback of listeners.get(name) || []) {
      try {
        callback(data)
      } catch (error) {
        console.error(`Baton: an ${name} listener failed`, error)
      }
    }
  },
}

export default Dispatcher
