/**
 * The AI image input (BatonAiImageField, baton/widgets/ai_image.html).
 *
 * - ai-image, on the file input: the buttons generating an image and its alt
 *   text (the alt_field, alt_chars and alt_language attributes of the input).
 *   The empty form of an inline gets them too: a new row clones them, and its
 *   input runs this again, binding the cloned buttons;
 * - ai-subject, on the preview of the saved image: a pin setting the subject
 *   of the image, dragged or placed with a click (or the arrow keys), stored
 *   as "x,y" percentages in the subject location field, which it replaces.
 *
 * No inline style in the template (a Content Security Policy may block them):
 * the position of the pin is set from here, through the CSSOM.
 */
import AI from '../ai'
import { controller } from '../core/controllers'
import { t } from '../core/i18n'

controller('ai-image', (input, { config }) => {
  if (!AI.config) return
  // without the credentials of Baton AI, no button (the subject pin still works)
  if (config.ai?.ready && config.ai?.enableImageGeneration) AI.imageGenerationButton(input)
  const altField = input.getAttribute('alt_field')
  if (altField && config.ai?.ready) {
    AI.visionButton(input, {
      target: altField,
      chars: input.getAttribute('alt_chars'),
      language: input.getAttribute('alt_language'),
    })
  }

  // the pin sets the subject location: its field is not needed in sight
  const locationField = input.getAttribute('subject_location_field')
  const locationInput = locationField && document.getElementById(relatedId(input, locationField))
  if (locationInput && !input.closest('.tabular')) {
    const box = locationInput.closest('.fieldBox') || locationInput.closest('.form-row')
    if (box && !box.classList.contains('errors') && !box.querySelector('.errorlist')) box.classList.add('hidden')
  }
})

function relatedId (input, name) {
  const lastDash = input.id.lastIndexOf('-')
  return lastDash !== -1 ? `${input.id.slice(0, lastDash)}-${name}` : `id_${name}`
}

const clamp = (value) => Math.min(Math.max(value, 0), 100)

controller('ai-subject', (preview) => {
  const input = document.getElementById(preview.dataset.inputId || '')
  const locationInput = input && document.getElementById(relatedId(input, preview.dataset.subjectLocationField || ''))
  const image = preview.querySelector('img')
  if (!locationInput || !image) return

  const pin = document.createElement('span')
  pin.className = 'baton-subject-pin'
  pin.tabIndex = 0
  pin.setAttribute('role', 'slider')
  pin.setAttribute('aria-label', t('imageSubject'))
  pin.setAttribute('aria-valuemin', '0')
  pin.setAttribute('aria-valuemax', '100')
  preview.append(pin)

  let current = { left: 50, top: 50 }

  const read = () => {
    const [left, top] = locationInput.value.split(',').map((part) => parseFloat(part))
    return Number.isFinite(left) && Number.isFinite(top) ? { left: clamp(left), top: clamp(top) } : null
  }

  const place = (perc, { store = true } = {}) => {
    current = { left: Math.round(clamp(perc.left)), top: Math.round(clamp(perc.top)) }
    pin.style.left = `${current.left}%`
    pin.style.top = `${current.top}%`
    pin.setAttribute('aria-valuenow', String(current.left))
    pin.setAttribute('aria-valuetext', `${current.left}%, ${current.top}%`)
    if (store) {
      const value = `${current.left},${current.top}`
      if (locationInput.value !== value) {
        locationInput.value = value
        locationInput.dispatchEvent(new Event('change', { bubbles: true }))
      }
    }
  }

  // from the pointer to percentages of the image
  const fromPointer = (event) => {
    const box = image.getBoundingClientRect()
    if (!box.width || !box.height) return null
    return { left: ((event.clientX - box.left) * 100) / box.width, top: ((event.clientY - box.top) * 100) / box.height }
  }

  const initial = read()
  // no value yet: the center
  place(initial || { left: 50, top: 50 }, { store: !initial })

  preview.addEventListener('click', (event) => {
    const perc = fromPointer(event)
    if (perc) place(perc)
  })

  pin.addEventListener('pointerdown', (event) => {
    event.preventDefault()
    pin.setPointerCapture(event.pointerId)
    pin.classList.add('is-dragging')
    const move = (moveEvent) => {
      const perc = fromPointer(moveEvent)
      if (perc) place(perc)
    }
    const stop = () => {
      pin.classList.remove('is-dragging')
      pin.removeEventListener('pointermove', move)
      pin.removeEventListener('pointerup', stop)
      pin.removeEventListener('pointercancel', stop)
    }
    pin.addEventListener('pointermove', move)
    pin.addEventListener('pointerup', stop)
    pin.addEventListener('pointercancel', stop)
  })

  pin.addEventListener('keydown', (event) => {
    const step = event.shiftKey ? 10 : 1
    const moves = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }
    if (!(event.key in moves)) return
    event.preventDefault()
    const [dx, dy] = moves[event.key]
    place({ left: current.left + dx, top: current.top + dy })
  })

  // the field changed by a script
  locationInput.addEventListener('change', () => {
    const perc = read()
    if (perc && (perc.left !== current.left || perc.top !== current.top)) place(perc, { store: false })
  })
})
