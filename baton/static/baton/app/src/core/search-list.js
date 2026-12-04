/**
 * A list with a search field in a panel: the switches of the breadcrumbs
 * (controllers/switcher.js) and the long selects (controllers/select-search.js)
 * share the markup (.baton-switcher), the matching and the keys.
 */

export const normalize = (text) => text.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase()

/** The words of a search, normalized: an item matches when its text has them all. */
export const terms = (query) => normalize(query).split(/\s+/).filter(Boolean)

export const matches = (text, words) => {
  const value = normalize(text)
  return words.every((word) => value.includes(word))
}

/**
 * The arrows move through the items shown (visible() gives them, in order),
 * from the search field too; Enter in the search field picks the first one;
 * Escape closes the panel.
 */
export function listKeys (panel, search, visible) {
  panel.addEventListener('keydown', (event) => {
    // one Escape closes, also from a search field with a text (it would only empty it)
    if (event.key === 'Escape' && panel.matches(':popover-open')) {
      event.preventDefault()
      panel.hidePopover()
      return
    }
    const shown = visible()
    if (!shown.length) return
    const index = shown.indexOf(document.activeElement)
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault()
      const step = event.key === 'ArrowDown' ? 1 : -1
      const next = index === -1 ? (step === 1 ? 0 : shown.length - 1) : (index + step + shown.length) % shown.length
      shown[next].focus()
    } else if ((event.key === 'Home' || event.key === 'End') && event.target !== search) {
      event.preventDefault()
      shown[event.key === 'Home' ? 0 : shown.length - 1].focus()
    } else if (event.key === 'Enter' && event.target === search) {
      event.preventDefault()
      shown[0].click()
    }
  })
}
