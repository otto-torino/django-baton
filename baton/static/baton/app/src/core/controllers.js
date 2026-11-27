/**
 * Behaviour attached to server-rendered markup.
 *
 * An element declares the controllers it wants with
 * data-baton-controller="name other-name"; each controller is a function
 * (element, context) => optional cleanup, run once per element. mount() runs
 * on page load and again on the markup added later (a new inline row, a dialog
 * filled by a request), so the same code serves both. Several setups can share
 * a name: they all run, in the order they were registered.
 */
const registry = new Map()
const mounted = new WeakMap()
let context = {}

export function controller (name, setup) {
  if (!registry.has(name)) registry.set(name, [])
  registry.get(name).push(setup)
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
      const setups = registry.get(name)
      if (!setups) continue
      done.add(name)
      for (const setup of setups) {
        try {
          setup(element, context)
        } catch (error) {
          console.error(`Baton: the ${name} controller failed`, error)
        }
      }
    }
  }
}
