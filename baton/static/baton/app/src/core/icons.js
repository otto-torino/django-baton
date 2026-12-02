/**
 * The Lucide icons the JS needs, bundled as inline svg strings.
 *
 * Icons in the templates come from the {% baton_icon %} tag instead; this list
 * stays small on purpose. icon(name) returns the same markup as the tag.
 */
import alertTriangle from 'lucide-static/icons/triangle-alert.svg?raw'
import check from 'lucide-static/icons/check.svg?raw'
import chevronDown from 'lucide-static/icons/chevron-down.svg?raw'
import chevronRight from 'lucide-static/icons/chevron-right.svg?raw'
import circleAlert from 'lucide-static/icons/circle-alert.svg?raw'
import circleCheck from 'lucide-static/icons/circle-check.svg?raw'
import ellipsisVertical from 'lucide-static/icons/ellipsis-vertical.svg?raw'
import gripVertical from 'lucide-static/icons/grip-vertical.svg?raw'
import info from 'lucide-static/icons/info.svg?raw'
import loader from 'lucide-static/icons/loader-circle.svg?raw'
import monitor from 'lucide-static/icons/monitor.svg?raw'
import moon from 'lucide-static/icons/moon.svg?raw'
import search from 'lucide-static/icons/search.svg?raw'
import sun from 'lucide-static/icons/sun.svg?raw'
import x from 'lucide-static/icons/x.svg?raw'
import cornerDownLeft from 'lucide-static/icons/corner-down-left.svg?raw'
import externalLink from 'lucide-static/icons/external-link.svg?raw'
import fileText from 'lucide-static/icons/file-text.svg?raw'
import historyIcon from 'lucide-static/icons/history.svg?raw'
import keyRound from 'lucide-static/icons/key-round.svg?raw'
import logOut from 'lucide-static/icons/log-out.svg?raw'
import panelLeftClose from 'lucide-static/icons/panel-left-close.svg?raw'
import plus from 'lucide-static/icons/plus.svg?raw'
import pin from 'lucide-static/icons/pin.svg?raw'
import chevronLeft from 'lucide-static/icons/chevron-left.svg?raw'
import imagePlus from 'lucide-static/icons/image-plus.svg?raw'
import languages from 'lucide-static/icons/languages.svg?raw'
import scanEye from 'lucide-static/icons/scan-eye.svg?raw'
import sparkles from 'lucide-static/icons/sparkles.svg?raw'
import spellCheck from 'lucide-static/icons/spell-check.svg?raw'
import tags from 'lucide-static/icons/tags.svg?raw'
import textQuote from 'lucide-static/icons/text-quote.svg?raw'
import keyboard from 'lucide-static/icons/keyboard.svg?raw'

const sources = {
  'triangle-alert': alertTriangle,
  check,
  'chevron-down': chevronDown,
  'chevron-right': chevronRight,
  'circle-alert': circleAlert,
  'circle-check': circleCheck,
  'ellipsis-vertical': ellipsisVertical,
  'grip-vertical': gripVertical,
  info,
  'loader-circle': loader,
  monitor,
  moon,
  search,
  sun,
  x,
  'corner-down-left': cornerDownLeft,
  'external-link': externalLink,
  'file-text': fileText,
  'history': historyIcon,
  'key-round': keyRound,
  'log-out': logOut,
  'panel-left-close': panelLeftClose,
  'plus': plus,
  pin,
  'chevron-left': chevronLeft,
  'image-plus': imagePlus,
  languages,
  'scan-eye': scanEye,
  sparkles,
  'spell-check': spellCheck,
  tags,
  'text-quote': textQuote,
  keyboard,
}

const cache = new Map()

function body (svg) {
  return svg.slice(svg.indexOf('>', svg.indexOf('<svg')) + 1, svg.lastIndexOf('</svg>')).trim()
}

// the icons that point somewhere: mirrored in a right-to-left page (as DIRECTIONAL in baton/icons.py)
const DIRECTIONAL = new Set(['chevron-left', 'chevron-right', 'chevrons-left', 'chevrons-right', 'arrow-left', 'arrow-right', 'panel-left-close', 'panel-left-open', 'log-out', 'log-in', 'undo-2', 'redo-2', 'external-link'])

export function icon (name, className = '') {
  if (!cache.has(name)) cache.set(name, sources[name] ? body(sources[name]) : '')
  const classes = ['b-icon', DIRECTIONAL.has(name) ? 'b-icon-flip' : '', className].filter(Boolean).join(' ')
  return `<svg class="${classes}" viewBox="0 0 24 24" aria-hidden="true">${cache.get(name)}</svg>`
}

export default icon
