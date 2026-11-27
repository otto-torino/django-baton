/**
 * Behaviour attached to server-rendered markup.
 *
 * An element declares the controllers it wants with
 * data-baton-controller="name other-name"; each controller is a function
 * (element, context) => optional cleanup, run once per element. mount() runs
 * on page load and again on the markup added later (a new inline row, a dialog
 * filled by a request), so the same code serves both.
 */
const registry = new Map()
const mounted = new WeakMap()
let context = {}

export function controller (name, setup) {
  registry.set(name, setup)
}

export function setContext (value) {
  context = value
}

export function mount (root = document) {
  const elements = []
  if (root instanceof Element && root.matches('[data-baton-controller]')) elements.push(root)
  elements.push(...root.querySelectorAll('[data-baton-controller]'))

  for (const element of elements) {
    const done = mounted.get(element) || new Set()
    mounted.set(element, done)
    for (const name of element.dataset.batonController.split(/\s+/).filter(Boolean)) {
      if (done.has(name)) continue
      const setup = registry.get(name)
      if (!setup) continue
      done.add(name)
      try {
        setup(element, context)
      } catch (error) {
        console.error(`Baton: the ${name} controller failed`, error)
      }
    }
  }
}
