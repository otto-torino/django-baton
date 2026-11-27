/**
 * Baton AI, public surface.
 *
 * Placeholder until the AI tools are ported to the new UI: it keeps the
 * interface projects and Baton's templates use (editor adapters, legacy hooks,
 * add* calls from the change form), so nothing breaks in the meantime, and
 * queues the add* calls for the real implementation.
 */
const adapters = []
const queued = []

const AI = {
  adapters,
  queued,
  registerEditorAdapter (adapter) {
    adapters.push(adapter)
  },
  addSummarization (...args) {
    queued.push(['addSummarization', args])
  },
  addVision (...args) {
    queued.push(['addVision', args])
  },
  addTagSuggestions (...args) {
    queued.push(['addTagSuggestions', args])
  },
  init () {},
}

export default AI
