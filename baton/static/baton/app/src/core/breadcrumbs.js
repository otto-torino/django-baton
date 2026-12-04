/**
 * The breadcrumbs of a template written for Django before 5.1: a <div> of
 * links and text separated by › (&rsaquo;), the last crumb a text glued to its
 * separator. Made into the list Django renders now, so that they look like the
 * others and the switches find their crumb. Nodes are moved, never parsed.
 */
export function normalizeBreadcrumbs () {
  const legacy = document.querySelector('#header div.breadcrumbs')
  if (!legacy) return
  const crumbs = [[]]
  for (const node of [...legacy.childNodes]) {
    if (node.nodeType === Node.ELEMENT_NODE) crumbs.at(-1).push(node)
    else if (node.nodeType === Node.TEXT_NODE) {
      node.textContent.split('›').forEach((text, index) => {
        if (index) crumbs.push([])
        if (text.trim()) crumbs.at(-1).push(document.createTextNode(text.trim()))
      })
    }
  }
  const list = document.createElement('ol')
  list.className = 'breadcrumbs'
  for (const nodes of crumbs.filter((nodes) => nodes.length)) {
    const item = document.createElement('li')
    item.append(...nodes)
    list.append(item)
  }
  const last = list.lastElementChild
  if (last && !last.querySelector('a')) last.setAttribute('aria-current', 'page')
  legacy.replaceWith(list)
}
