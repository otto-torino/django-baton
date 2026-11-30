/**
 * Baton AI: the tools of the change form backed by Baton's AI service.
 *
 * - translations: "Translate" in the object tools fills the empty versions of
 *   the translated fields (django-modeltranslation, `_<lang>` suffixes);
 * - corrections: a spell check button beside the label of the fields matching
 *   AI.CORRECTION_SELECTORS (or Ctrl/Cmd + click on them), the proposal shown
 *   as a diff;
 * - summaries, alt texts (vision), image generation, tag suggestions: wired by
 *   the change form (baton_summarize_fields, baton_vision_fields,
 *   baton_tag_suggestion_fields) and by BatonAiImageField.
 *
 * The requests go to Baton's own views (baton/views.py), which sign them for the
 * service. Rich text editors take part through editor adapters (see
 * CKEditorAdapter for the contract), registered with registerEditorAdapter, or
 * through the legacy *Hook functions.
 *
 * Everything put in the page from data (field values, answers, labels) is text,
 * never html.
 */
import { diffChars } from 'diff'

import { $$, escape, html } from '../core/dom'
import { t } from '../core/i18n'
import { icon } from '../core/icons'
import Modal from '../core/modal'
import { notify } from '../core/toasts'

/**
 * Built-in editor adapter for django-ckeditor (CKEditor 4).
 *
 * An editor adapter exposes a uniform interface used by Baton AI to discover
 * rich-text fields and to read/write their content, regardless of the editor
 * implementation. Third party editors (e.g. django-editor-js) can register
 * their own adapter via `Baton.AI.registerEditorAdapter(...)`.
 *
 * Adapter contract:
 *   getFields()              -> array of field ids owned by the editor
 *   getValue(fieldId)        -> field value, or undefined if not owned
 *   setValue(fieldId, value) -> true if handled, false if not owned
 *   setCorrect(fieldId, icon)-> true if handled, false if not owned; icon is an Element
 *   getWidget(fieldId)       -> optional, the element wrapping the editor, or null if not owned:
 *                               the buttons of the field go after it
 *   getFooter(fieldId)       -> optional, a row under the editor, or null if not owned: the buttons
 *                               of the field go at its start, before getWidget is asked
 */
const ckeditorWidget = (fieldId) =>
  window.CKEDITOR?.instances[fieldId] ? document.getElementById(fieldId)?.closest('.django-ckeditor-widget') || null : null

const CKEditorAdapter = {
  name: 'ckeditor',
  getFields () {
    return window.CKEDITOR ? Object.keys(window.CKEDITOR.instances) : []
  },
  getValue (fieldId) {
    return window.CKEDITOR?.instances[fieldId]?.getData()
  },
  setValue (fieldId, value) {
    if (!window.CKEDITOR?.instances[fieldId]) return false
    window.CKEDITOR.instances[fieldId].setData(value)
    return true
  },
  setCorrect (fieldId, mark) {
    const widget = ckeditorWidget(fieldId)
    if (!widget) return false
    widget.after(mark)
    return true
  },
  getWidget: ckeditorWidget,
}

const byId = (id) => (id ? document.getElementById(id) : null)

function csrfToken () {
  const input = document.querySelector('input[name="csrfmiddlewaretoken"]')
  if (input?.value) return input.value
  const cookie = document.cookie.split(';').map((part) => part.trim()).find((part) => part.startsWith('csrftoken='))
  return cookie ? decodeURIComponent(cookie.slice('csrftoken='.length)) : ''
}

/** POST json to one of Baton's AI views; rejects with the message of the answer. */
async function post (url, payload) {
  const response = await fetch(url, {
    method: 'POST',
    credentials: 'same-origin',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': csrfToken(),
      'X-Requested-With': 'XMLHttpRequest',
    },
    body: JSON.stringify(payload),
  })
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    throw new Error(data?.data?.message || data?.message || response.statusText || String(response.status))
  }
  return data || {}
}

function reportError (error, key = 'aiApiError') {
  notify('error', error?.message ? `${t(key)}: ${error.message}` : t(key))
}

/** A button working: disabled, its icon a spinner. Returns the function restoring it. */
function busy (button) {
  if (!button) return () => {}
  const disabled = button.disabled
  const original = button.querySelector('svg')
  const spinner = html(icon('loader-circle', 'animate-spin'))
  if (original) original.replaceWith(spinner)
  else button.prepend(spinner)
  button.disabled = true
  button.setAttribute('aria-busy', 'true')
  return () => {
    if (original && spinner.isConnected) spinner.replaceWith(original)
    else spinner.remove()
    button.disabled = disabled
    button.removeAttribute('aria-busy')
  }
}

function makeButton ({ id, iconName, label, className = 'b-btn b-btn-sm', iconOnly = false }) {
  const button = document.createElement('button')
  button.type = 'button'
  button.className = `${className} baton-ai-button`
  button.dataset.batonButton = ''
  if (id) button.id = id
  button.innerHTML = icon(iconName)
  if (iconOnly) {
    button.setAttribute('aria-label', label)
    button.title = label
  } else {
    const text = document.createElement('span')
    text.textContent = label
    button.append(text)
  }
  return button
}

// listeners bound once per button: the cloned buttons of a new inline row get theirs
const bound = new WeakSet()

function bindOnce (button, handler) {
  if (bound.has(button)) return
  bound.add(button)
  button.addEventListener('click', handler)
}

/** The row of AI buttons right after an element, created if needed. */
function actionsAfter (element) {
  const next = element.nextElementSibling
  if (next?.classList.contains('baton-ai-actions')) return next
  const actions = document.createElement('div')
  actions.className = 'baton-ai-actions'
  element.after(actions)
  return actions
}

/** The id of a sibling field: in the same inline row, or in the main form. */
function relatedId (field, name) {
  const id = field.id || ''
  const lastDash = id.lastIndexOf('-')
  return lastDash !== -1 ? `${id.slice(0, lastDash)}-${name}` : `id_${name}`
}

/** The text of some html, keeping the blocks on their own lines. */
function htmlToText (markup) {
  const spaced = String(markup ?? '').replace(/<\/(p|div|h[1-6]|li|blockquote|pre|tr)>|<br\s*\/?>/gi, '$&\n')
  return (new DOMParser().parseFromString(spaced, 'text/html').body.textContent || '').trim()
}

const languageSuffix = (language) => String(language).replace(/-/g, '_')

let uid = 0
const nextId = () => `baton-ai-${++uid}`

const AI = {
  config: null,
  // Registered third party editor adapters, checked before the built-in ones
  editorAdapters: [],
  // add* calls made before init()
  queued: [],

  /** Called by Baton.init(), before the controllers run. */
  init (config, page) {
    this.config = config
    this.page = page
    const ai = config.ai || {}
    const form = page === 'change_form' || page === 'add_form'
    if (ai.enableTranslations && form) this.activateTranslations()
    if (ai.enableCorrections && form) {
      this.activateCorrections()
      this.bindCorrectionShortcut()
      // the rows added later to an inline
      document.addEventListener('formset:added', (event) => this.activateCorrections(event.target))
    }
    for (const [method, args] of this.queued.splice(0)) this[method](...args)
  },

  later (method, args) {
    if (this.config) return false
    this.queued.push([method, args])
    return true
  },

  decodeHtml (markup) {
    const txt = document.createElement('textarea')
    txt.innerHTML = markup
    return txt.value
  },

  getBase64 (file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader()
      reader.readAsDataURL(file)
      reader.onload = () => resolve(reader.result)
      reader.onerror = (error) => reject(error)
    })
  },

  async urlToBase64 (url) {
    // fetch a same-origin image (e.g. an already saved one) and turn it into a
    // base64 data url, so we can send the bytes inline instead of a url the
    // remote AI api may not be able to reach (e.g. localhost during development)
    const response = await fetch(url, { credentials: 'same-origin' })
    if (!response.ok) throw new Error(response.statusText)
    return this.getBase64(await response.blob())
  },

  /** Label text of a field, without the asterisk or the colon. */
  labelText (fieldId) {
    if (!fieldId) return ''
    const label = document.querySelector(`label[for="${CSS.escape(fieldId)}"]`)
    return (label?.textContent || '').replace(/\s+/g, ' ').replace(/:\s*$/, '').trim()
  },

  /** Write a value in a field, through its editor if it has one. */
  setFieldValue (fieldId, value) {
    if (this.setEditorFieldValue(fieldId, value)) return true
    const field = byId(fieldId)
    if (!field) return false
    field.value = value
    // the input event updates the counter of a textarea
    field.dispatchEvent(new Event('input', { bubbles: true }))
    field.dispatchEvent(new Event('change', { bubbles: true }))
    return true
  },

  /** Whether a field exists, as an element or as an editor field. */
  hasField (fieldId, editorFields = this.getEditorFields()) {
    return Boolean(byId(fieldId)) || editorFields.includes(fieldId)
  },

  // --- translations ---

  translationSources () {
    const suffix = `_${languageSuffix(this.config.defaultLanguage)}`
    const ids = new Set()
    for (const element of $$('input[id], textarea[id], select[id]')) {
      if (element.id.endsWith(suffix) && !element.id.includes('__prefix__')) ids.add(element.id)
    }
    for (const id of this.getEditorFields()) {
      if (id.endsWith(suffix) && !id.includes('__prefix__')) ids.add(id)
    }
    return [...ids]
  },

  baseId (fieldId) {
    return fieldId.slice(0, -(languageSuffix(this.config.defaultLanguage).length + 1))
  },

  activateTranslations () {
    const others = this.config.otherLanguages || []
    if (!others.length) return
    const editorFields = this.getEditorFields()
    const hasTranslations = this.translationSources().some((id) =>
      others.some((language) => this.hasField(`${this.baseId(id)}_${languageSuffix(language)}`, editorFields)),
    )
    if (!hasTranslations || byId('translate-tool')) return

    const button = makeButton({ id: 'translate-tool', iconName: 'languages', label: t('translate'), className: 'b-btn' })
    button.addEventListener('click', () => this.translate(button))
    const item = document.createElement('li')
    item.append(button)
    let tools = document.querySelector('ul.object-tools')
    if (!tools) {
      // the add form has no object tools of its own
      tools = document.createElement('ul')
      tools.className = 'object-tools'
      const place = document.querySelector('.titles-and-tools')
      if (place) place.append(tools)
      else byId('content-main')?.prepend(tools)
    }
    tools.prepend(item)
  },

  async translate (button) {
    const { defaultLanguage, otherLanguages = [] } = this.config
    const editorFields = this.getEditorFields()
    const items = []
    for (const fieldId of this.translationSources()) {
      const baseId = this.baseId(fieldId)
      const isEditor = editorFields.includes(fieldId)
      const sourceText = this.fieldText(fieldId)
      // editors may hold markup even when empty, the text is what counts
      if (sourceText === '' || (isEditor && !htmlToText(sourceText))) continue
      const missing = otherLanguages.filter((language) => {
        const targetId = `${baseId}_${languageSuffix(language)}`
        return this.hasField(targetId, editorFields) && this.fieldText(targetId) === ''
      })
      if (missing.length) {
        items.push({
          text: isEditor ? this.decodeHtml(sourceText) : sourceText,
          field: baseId,
          languages: missing,
          defaultLanguage,
        })
      }
    }
    if (!items.length) {
      notify('info', t('nothingToTranslate'))
      return
    }

    const done = busy(button)
    let data
    try {
      data = await post(this.config.ai.translateApiUrl, { items, model: this.config.ai.translationsModel })
    } catch (error) {
      reportError(error)
      return
    } finally {
      done()
    }
    // an empty translation never blanks its field
    let empty = false
    for (const item of data.data?.items || []) {
      if (!item.translation?.trim()) {
        empty = true
        continue
      }
      this.setFieldValue(`${item.id}_${languageSuffix(item.language)}`, item.translation)
    }
    if (empty) notify('warning', t('aiEmptyAnswer'))
  },

  // --- vision (alt text) ---

  /**
   * A button generating the alt text of an image, written in conf.target (a
   * field of the same form or inline row). fieldSelector is a selector, an
   * element or a list of elements.
   */
  addVision (fieldSelector, conf = {}, _onlyEvents = false) {
    if (this.later('addVision', [fieldSelector, conf])) return
    const fields = typeof fieldSelector === 'string' ? $$(fieldSelector) : [].concat(fieldSelector || [])
    for (const field of fields) this.visionButton(field, conf)
  },

  visionButton (field, conf) {
    if (!conf?.target || !field?.id) return
    let id = `vision-button-${field.id}`
    const first = byId(id)
    if (first && first.dataset.batonAiTarget !== conf.target) id = `${id}-${conf.target}`
    let button = byId(id)
    if (!button) {
      const targetText = this.labelText(relatedId(field, conf.target))
      button = makeButton({ id, iconName: 'scan-eye', label: `${t('generateAltText')}${targetText ? `: ${targetText}` : ''}` })
      button.dataset.batonAiTarget = conf.target
      actionsAfter(field).append(button)
    }
    bindOnce(button, () => this.handleVision(field, conf, button))
  },

  async handleVision (field, conf, button) {
    if (!conf?.target) return
    const targetId = relatedId(field, conf.target)
    // do not overwrite an already filled target, as the translations
    if (this.fieldText(targetId) !== '') {
      notify('info', t('visionTargetFilled', { target: this.labelText(targetId) }))
      return
    }

    const done = busy(button)
    try {
      let url
      if (field.files?.length) {
        url = await this.getBase64(field.files[0])
      } else {
        const link = field.closest('.file-upload')?.querySelector('a[data-url], a[href]')
        const path = link?.dataset.url || link?.getAttribute('href')
        if (path && path !== '#') {
          // the saved image is served by this (possibly local) server: read it from
          // the page and send it as base64, so the remote api does not need to fetch
          // a url it may not reach (e.g. localhost). fall back to the raw url on error
          const absolute = new URL(path, window.location.href).href
          try {
            url = await this.urlToBase64(absolute)
          } catch {
            url = absolute
          }
        }
      }
      if (!url) {
        notify('warning', t('visionNoImage'))
        return
      }
      const data = await post(this.config.ai.visionApiUrl, {
        id: field.id,
        url,
        chars: parseInt(conf.chars || 100, 10),
        language: conf.language || this.config.defaultLanguage,
        model: this.config.ai.visionModel,
      })
      const description = data.data?.description
      if (!description?.trim()) notify('warning', t('aiEmptyAnswer'))
      else this.setFieldValue(targetId, description)
    } catch (error) {
      reportError(error)
    } finally {
      done()
    }
  },

  // --- summaries ---

  /** A button under conf.target writing in it a summary of fieldName. */
  addSummarization (fieldName, conf = {}) {
    if (this.later('addSummarization', [fieldName, conf])) return
    const fieldId = `id_${fieldName}`
    if (!conf.target || !this.hasField(fieldId)) return
    const button = makeButton({ iconName: 'text-quote', label: `${t('summarizeFrom')}: ${this.labelText(fieldId)}` })
    button.addEventListener('click', () => this.handleSummarization(fieldId, conf))
    // the button sits under the field it fills, which may live in another tab than the summarized one:
    // on the left of the counter of the editor or of the textarea, else under the whole editor
    this.addFieldButton(`id_${conf.target}`, button)
  },

  /** Put a button of a field in its footer (the start of it), else right under it. */
  addFieldButton (fieldId, button) {
    const footer = this.getEditorFieldFooter(fieldId) || byId(`${fieldId}_baton_footer`)
    if (footer) {
      let actions = [...footer.children].find((child) => child.classList.contains('baton-field-actions'))
      if (!actions) {
        actions = document.createElement('div')
        actions.className = 'baton-field-actions'
        footer.prepend(actions)
      }
      actions.append(button)
      return true
    }
    const anchor = this.getEditorFieldWidget(fieldId) || byId(fieldId)
    if (!anchor) return false
    actionsAfter(anchor).append(button)
    return true
  },

  handleSummarization (fieldId, conf) {
    const targetLabel = this.labelText(`id_${conf.target}`)
    // editors may return markup even when empty, so the text is what counts
    if (!htmlToText(this.fieldText(fieldId))) {
      notify('warning', t('emptySummarySource', { target: targetLabel, source: this.labelText(fieldId) }))
      return
    }
    const id = nextId()
    const content = html(`
      <div class="baton-ai-form">
        <div class="baton-ai-form-row">
          <label class="b-label" for="${id}-words">${escape(t('words'))}</label>
          <input type="number" min="1" step="1" class="b-input baton-ai-words" id="${id}-words">
        </div>
        <label class="baton-ai-check">
          <input type="checkbox" class="b-checkbox baton-ai-bulleted" id="${id}-bulleted">
          <span>${escape(t('useBulletedList'))}</span>
        </label>
      </div>`)
    content.querySelector('.baton-ai-words').value = String(conf.words || 100)
    content.querySelector('.baton-ai-bulleted').checked = Boolean(conf.useBulletedList)

    const modal = new Modal({
      title: `${t('generateSummary')} - ${targetLabel}`,
      size: 'md',
      content,
      actionBtnLabel: t('generate'),
      actionBtnCb: () => this.summarize(fieldId, conf, modal),
      onClose: (dialog) => dialog.destroy(),
    })
    modal.open()
  },

  async summarize (fieldOrId, conf, modal) {
    const fieldId = typeof fieldOrId === 'string' ? fieldOrId : fieldOrId?.id
    const wordsInput = modal.body.querySelector('.baton-ai-words')
    const words = parseInt(wordsInput.value, 10)
    if (!words || words < 1) {
      wordsInput.setAttribute('aria-invalid', 'true')
      wordsInput.focus()
      return
    }
    if (!conf.target) return
    const markup = this.getEditorFieldValue(fieldId)
    const payload = {
      id: fieldId,
      text: markup ? this.decodeHtml(markup) : byId(fieldId)?.value || '',
      words,
      useBulletedList: modal.body.querySelector('.baton-ai-bulleted').checked,
      language: conf.language || this.config.defaultLanguage,
      model: this.config.ai.summarizationsModel,
    }
    const done = busy(modal.actionButton)
    let data
    try {
      data = await post(this.config.ai.summarizeApiUrl, payload)
    } catch (error) {
      reportError(error)
      return
    } finally {
      done()
    }
    // closed while waiting: the user changed their mind
    if (!modal.isOpen) return
    const summary = data.data?.summary
    if (!summary?.trim()) notify('warning', t('aiEmptyAnswer'))
    else this.setFieldValue(`id_${conf.target}`, summary)
    modal.close()
  },

  // --- image generation ---

  /** A button opening the image generation dialog of the file input id_<fieldName>. */
  addImageGeneration (fieldName, _onlyEvents = false) {
    if (this.later('addImageGeneration', [fieldName])) return
    const input = byId(`id_${fieldName}`)
    if (input) this.imageGenerationButton(input)
  },

  imageGenerationButton (input) {
    const id = `generate-image-${input.name}`
    let button = byId(id)
    if (!button) {
      button = makeButton({ id, iconName: 'image-plus', label: t('generateImageFromAI') })
      actionsAfter(input).append(button)
    }
    bindOnce(button, () => this.openImageGeneration(input))
  },

  openImageGeneration (input) {
    const id = nextId()
    const content = html(`
      <div class="baton-ai-form">
        <div class="baton-ai-form-row">
          <label class="b-label" for="${id}-name">${escape(t('fileName'))}</label>
          <input class="b-input baton-ai-image-name" id="${id}-name" value="ai_image">
        </div>
        <div class="baton-ai-form-row">
          <label class="b-label" for="${id}-ratio">${escape(t('aspectRatio'))}</label>
          <select class="b-select baton-ai-image-ratio" id="${id}-ratio">
            <option value="1">1024×1024</option>
            <option value="2">1536×1024</option>
            <option value="3">1024×1536</option>
          </select>
        </div>
        <div class="baton-ai-form-row">
          <label class="b-label" for="${id}-prompt">${escape(t('describeImageContent'))}</label>
          <textarea class="b-textarea baton-ai-image-prompt" id="${id}-prompt" rows="4" autofocus></textarea>
        </div>
        <div class="baton-ai-image-preview" hidden></div>
      </div>`)
    const prompt = content.querySelector('.baton-ai-image-prompt')
    const preview = content.querySelector('.baton-ai-image-preview')

    const use = (image) => {
      const name = content.querySelector('.baton-ai-image-name').value.trim()
      const file = new File([this.dataURItoBlob(`data:image/png;base64,${image}`)], `${name || 'image'}.png`, {
        type: 'image/png',
        lastModified: Date.now(),
      })
      input.files = this.fileListItems([file])
      input.dispatchEvent(new Event('change', { bubbles: true }))
      modal.close()
    }

    const generate = async () => {
      if (!prompt.value.trim()) {
        prompt.setAttribute('aria-invalid', 'true')
        prompt.focus()
        return
      }
      prompt.removeAttribute('aria-invalid')
      const done = busy(modal.actionButton)
      let image
      try {
        image = await this.generateImage(input, prompt.value, content.querySelector('.baton-ai-image-ratio').value)
      } catch (error) {
        reportError(error, 'imageGenerationError')
        return
      } finally {
        done()
      }
      if (!modal.isOpen) return
      if (!image) {
        notify('error', t('imageGenerationError'))
        return
      }
      const img = new Image()
      img.alt = ''
      img.src = `data:image/png;base64,${image}`
      preview.replaceChildren(img)
      preview.hidden = false
      modal.update({ actionBtnLabel: t('useImage'), actionBtnCb: () => use(image) })
    }

    // a new description asks for a new image
    prompt.addEventListener('input', () => {
      if (modal.options.actionBtnCb !== generate) modal.update({ actionBtnLabel: t('generate'), actionBtnCb: generate })
    })

    const modal = new Modal({
      title: t('generateImageFromAI'),
      size: 'md',
      content,
      actionBtnLabel: t('generate'),
      actionBtnCb: generate,
      onClose: (dialog) => dialog.destroy(),
    })
    modal.open()
    return modal
  },

  /** The generated image, as base64 png data. */
  async generateImage (field, prompt, aspectRatio) {
    const data = await post(this.config.ai.generateImageApiUrl, {
      id: field?.id,
      prompt,
      format: aspectRatio,
      model: this.config.ai.imagesModel,
    })
    return data.data?.base64Image
  },

  dataURItoBlob (dataURI) {
    const [header, base64] = dataURI.split(',')
    const type = header.match(/^data:([^;]+)/)?.[1] || 'image/png'
    const binary = atob(base64)
    const bytes = new Uint8Array(binary.length)
    for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i)
    return new Blob([bytes], { type })
  },

  fileListItems (files) {
    const transfer = new DataTransfer()
    for (const file of files) transfer.items.add(file)
    return transfer.files
  },

  // --- tag suggestions ---

  addTagSuggestions (fieldName, conf, appLabel, modelName) {
    if (this.later('addTagSuggestions', [fieldName, conf, appLabel, modelName])) return
    const field = byId(`id_${fieldName}`)
    const id = `suggest-tags-${fieldName}`
    if (!field || byId(id)) return
    const button = makeButton({ id, iconName: 'tags', label: t('suggestTags') })
    button.addEventListener('click', () => this.suggestTags(field, fieldName, conf || {}, appLabel, modelName, button))
    // after the add link of the related field, and after the SelectFilter, which
    // takes the place of the select once the page has loaded
    const actions = actionsAfter(field.closest('.related-widget-wrapper') || field)
    actions.classList.add('baton-tag-suggestions')
    actions.append(button)
  },

  getTagSuggestionSourceFieldId (sourceField) {
    const languages = [this.config.defaultLanguage, ...(this.config.otherLanguages || [])].filter(Boolean)
    const candidates = [`id_${sourceField}`, ...languages.map((language) => `id_${sourceField}_${languageSuffix(language.split('-')[0])}`)]
    const editorFields = this.getEditorFields()
    return [...new Set(candidates)].find((fieldId) => this.hasField(fieldId, editorFields)) || null
  },

  async suggestTags (field, fieldName, conf, appLabel, modelName, button) {
    const editorFields = this.getEditorFields()
    const content = {}
    for (const sourceField of conf.source_fields || []) {
      const fieldId = this.getTagSuggestionSourceFieldId(sourceField, conf)
      if (!fieldId) continue
      const value = this.fieldText(fieldId)
      if (value) content[sourceField] = editorFields.includes(fieldId) ? this.decodeHtml(value) : value
    }

    const done = busy(button)
    let data
    try {
      data = await post(this.config.ai.suggestTagsApiUrl, {
        id: field.id,
        appLabel,
        modelName,
        field: fieldName,
        content,
        selected: this.getSelectedTagValues(field),
        model: this.config.ai.tagSuggestionsModel,
      })
    } catch (error) {
      reportError(error)
      return
    } finally {
      done()
    }
    this.showTagSuggestions(field, data.data || {}, { appLabel, modelName, fieldName, conf })
  },

  getSelectedTagValues (field) {
    const fieldId = field.id
    if (fieldId && /_from$/.test(fieldId)) {
      const toId = fieldId.replace(/_from$/, '_to')
      if (window.SelectBox?.cache?.[toId]) return window.SelectBox.cache[toId].map((item) => item.value)
      return [...(byId(toId)?.options || [])].map((option) => option.value)
    }
    if (field.multiple) return [...field.selectedOptions].map((option) => option.value)
    return field.value ? [field.value] : []
  },

  tagConfidenceBadge (confidence) {
    if (confidence === null || confidence === undefined || confidence === '') return null
    const value = Number(confidence)
    if (Number.isNaN(value)) return null
    // green for high confidence, yellow for medium, red for low
    const tone = value >= 0.8 ? 'bg-success-subtle text-success' : value >= 0.5 ? 'bg-warning-subtle text-warning' : 'bg-danger-subtle text-danger'
    const badge = document.createElement('span')
    badge.className = `b-badge baton-ai-confidence ${tone}`
    badge.textContent = `${Math.round(value * 100)}%`
    return badge
  },

  tagList (title, tags, type) {
    const section = document.createElement('section')
    section.className = 'baton-ai-section'
    const heading = document.createElement('h3')
    heading.className = 'baton-ai-section-title'
    heading.textContent = title
    const list = document.createElement('ul')
    list.className = 'baton-ai-tag-list'
    tags.forEach((tag, index) => {
      const item = document.createElement('li')
      const label = document.createElement('label')
      label.className = 'baton-ai-check'
      const checkbox = document.createElement('input')
      checkbox.type = 'checkbox'
      checkbox.className = 'b-checkbox'
      checkbox.id = type === 'existing' ? `baton-ai-tag-${tag.id}` : `baton-ai-new-tag-${index}`
      checkbox.value = type === 'existing' ? tag.id : tag.label
      checkbox.dataset.tagType = type
      checkbox.dataset.label = tag.label
      // suggestions below the confidence threshold are shown unchecked
      checkbox.checked = tag.preselected !== false
      const text = document.createElement('span')
      text.textContent = tag.label
      label.append(checkbox, text)
      const badge = this.tagConfidenceBadge(tag.confidence)
      if (badge) label.append(badge)
      item.append(label)
      list.append(item)
    })
    section.append(heading, list)
    return section
  },

  showTagSuggestions (field, suggestions, context) {
    const existing = suggestions.existing || []
    const newTags = suggestions.new || []
    const content = document.createElement('div')
    content.className = 'baton-ai-form'
    if (!existing.length && !newTags.length) {
      const empty = document.createElement('p')
      empty.className = 'baton-ai-empty'
      empty.textContent = t('noTagSuggestions')
      content.append(empty)
    }
    if (existing.length) content.append(this.tagList(t('existingTags'), existing, 'existing'))
    if (newTags.length) content.append(this.tagList(t('newTagCandidates'), newTags, 'new'))

    const modal = new Modal({
      title: t('tagSuggestions'),
      content,
      size: 'md',
      actionBtnLabel: t('useSelectedTags'),
      actionBtnCb: existing.length || newTags.length ? () => this.applySelectedTags(field, modal, context) : null,
      onClose: (dialog) => dialog.destroy(),
    })
    modal.open()
    return modal
  },

  async applySelectedTags (field, modal, context) {
    const checked = (type) => $$(`input[data-tag-type="${type}"]:checked`, modal.body)
    const existingTags = checked('existing').map((input) => ({ id: input.value, label: input.dataset.label }))
    const newLabels = checked('new').map((input) => input.value)
    let created = []
    if (newLabels.length) {
      const done = busy(modal.actionButton)
      try {
        const data = await post(this.config.ai.createTagsApiUrl, {
          appLabel: context.appLabel,
          modelName: context.modelName,
          field: context.fieldName,
          labels: newLabels,
        })
        created = data.data?.tags || []
      } catch (error) {
        reportError(error)
        return
      } finally {
        done()
      }
    }
    this.applyTagObjects(field, existingTags.concat(created))
    modal.close()
  },

  /** The legacy callback form of the request creating new tags. */
  async createSelectedTags (context, labels, cb) {
    try {
      const data = await post(this.config.ai.createTagsApiUrl, {
        appLabel: context.appLabel,
        modelName: context.modelName,
        field: context.fieldName,
        labels,
      })
      cb(data.data?.tags || [])
    } catch (error) {
      reportError(error)
    }
  },

  applyTagObjects (field, tags) {
    if (this.applyTagObjectsToSelectFilter(field, tags)) return
    const values = new Set(this.getSelectedTagValues(field))
    for (const tag of tags) {
      const value = String(tag.id)
      values.add(value)
      if (![...field.options].some((option) => option.value === value)) field.add(new Option(tag.label, value, true, true))
    }
    if (field.multiple) {
      for (const option of field.options) option.selected = values.has(option.value)
    } else if (tags.length) {
      field.value = String(tags[tags.length - 1].id)
    }
    field.dispatchEvent(new Event('change', { bubbles: true }))
  },

  applyTagObjectsToSelectFilter (field, tags) {
    const SelectBox = window.SelectBox
    const fromId = field.id
    if (!fromId || !/_from$/.test(fromId) || !SelectBox) return false
    const toId = fromId.replace(/_from$/, '_to')
    if (!byId(fromId) || !byId(toId)) return false

    if (!SelectBox.cache[fromId]) SelectBox.init(fromId)
    if (!SelectBox.cache[toId]) SelectBox.init(toId)

    for (const tag of tags) {
      const value = String(tag.id)
      if (SelectBox.cache_contains(toId, value)) continue
      const source = (SelectBox.cache[fromId] || []).find((item) => item.value === value)
      SelectBox.add_to_cache(toId, { value, text: source ? source.text : tag.label, displayed: 1 })
      if (source) SelectBox.delete_from_cache(fromId, value)
    }
    SelectBox.redisplay(fromId)
    SelectBox.redisplay(toId)

    const baseId = fromId.replace(/_from$/, '')
    const SelectFilter = window.SelectFilter
    for (const method of ['refresh_icons', 'refresh_filtered_selects', 'refresh_filtered_warning']) {
      if (typeof SelectFilter?.[method] === 'function') SelectFilter[method](baseId)
    }
    byId(toId).dispatchEvent(new Event('change', { bubbles: true }))
    return true
  },

  // --- corrections ---

  getCorrectionLanguage (fieldId) {
    let locale = this.config.defaultLanguage
    for (const language of this.config.otherLanguages || []) {
      if (fieldId.endsWith(`_${languageSuffix(language)}`)) locale = language
    }
    return locale
  },

  isEnabledCorrectionField (field) {
    return (this.config.ai.correctionSelectors || []).some((selector) => {
      try {
        return field.matches(selector)
      } catch {
        return false
      }
    })
  },

  /** The spell check buttons, beside the labels of the fields under root. */
  activateCorrections (root = document) {
    const scope = root === document ? byId('content-main') || document : root
    if (!(scope instanceof Element || scope instanceof Document)) return
    const editorFields = this.getEditorFields()
    for (const label of $$('label[for]', scope)) {
      const fieldId = label.htmlFor
      if (!fieldId || fieldId.includes('__prefix__') || byId(`correct-${fieldId}`)) continue
      const field = byId(fieldId)
      if (!editorFields.includes(fieldId) && !(field && this.isEnabledCorrectionField(field))) continue
      const button = makeButton({
        id: `correct-${fieldId}`,
        iconName: 'spell-check',
        label: t('checkSpelling'),
        className: 'b-btn b-btn-ghost b-btn-icon b-btn-sm baton-ai-correct',
        iconOnly: true,
      })
      button.addEventListener('click', () => this.handleCorrection(fieldId, button))
      // the label and its tools on a row, the button outside the label (it would
      // be part of the name of the field)
      let row = label.parentElement
      if (!row.classList.contains('baton-field-label-row')) {
        row = document.createElement('div')
        row.className = 'baton-field-label-row'
        label.before(row)
        row.append(label)
      }
      row.append(button)
    }
  },

  /** Ctrl + click (Cmd + click) on a field checks its spelling too. */
  bindCorrectionShortcut () {
    document.addEventListener('click', (event) => {
      if (!(event.ctrlKey || event.metaKey)) return
      const field = event.target
      if (!(field instanceof Element) || !field.id || field.id.includes('__prefix__') || !field.closest('#content-main')) return
      if (!this.isEnabledCorrectionField(field)) return
      this.handleCorrection(field.id, byId(`correct-${field.id}`))
    })
  },

  handleCorrection (fieldId, button) {
    let text
    if (this.getEditorFields().includes(fieldId)) {
      text = this.decodeHtml(this.getEditorFieldValue(fieldId) ?? '')
    } else {
      const field = byId(fieldId)
      if (field && (field.type === 'text' || field.tagName === 'TEXTAREA')) text = field.value
    }
    if (text?.trim()) this.correct(fieldId, text, button)
  },

  async correct (fieldOrId, text, button) {
    const fieldId = typeof fieldOrId === 'string' ? fieldOrId : fieldOrId?.id
    const done = busy(button || byId(`correct-${fieldId}`))
    let data
    try {
      data = await post(this.config.ai.correctApiUrl, {
        id: fieldId,
        text,
        language: this.getCorrectionLanguage(fieldId),
        model: this.config.ai.correctionsModel,
      })
    } catch (error) {
      reportError(error)
      return
    } finally {
      done()
    }
    const corrected = data?.data?.text
    if (!corrected?.trim()) notify('warning', t('aiEmptyAnswer'))
    else if (corrected.trim() === text.trim()) this.markCorrect(fieldId)
    else this.showCorrection(fieldId, text, corrected)
  },

  /** A check beside the field: nothing to correct. */
  markCorrect (fieldId) {
    byId(`${fieldId}_baton_correct`)?.remove()
    const mark = document.createElement('span')
    mark.id = `${fieldId}_baton_correct`
    mark.className = 'baton-ai-correct-ok'
    mark.title = t('noCorrections')
    mark.innerHTML = icon('check')
    if (!this.setEditorFieldCorrect(fieldId, mark)) {
      const anchor = byId(`correct-${fieldId}`) || byId(fieldId)
      anchor?.after(mark)
      // gone at the next change
      byId(fieldId)?.addEventListener('input', () => mark.remove(), { once: true })
    }
    notify('success', t('noCorrections'))
  },

  showCorrection (fieldId, text, corrected) {
    const isEditor = this.getEditorFields().includes(fieldId)
    // the markup of an editor is shown as its text
    const original = isEditor ? htmlToText(text) : text
    const proposal = isEditor ? htmlToText(corrected) : corrected

    const content = document.createElement('div')
    content.className = 'baton-ai-correction'
    const column = (title, fill) => {
      const section = document.createElement('section')
      section.className = 'baton-ai-section'
      const heading = document.createElement('h3')
      heading.className = 'baton-ai-section-title'
      heading.textContent = title
      const body = document.createElement('div')
      body.className = 'baton-ai-text'
      fill(body)
      section.append(heading, body)
      content.append(section)
    }
    column(t('Original'), (body) => { body.textContent = original })
    column(t('Correction'), (body) => { body.textContent = proposal })
    column(t('Diff'), (body) => {
      body.classList.add('baton-ai-diff')
      for (const part of diffChars(original, proposal)) {
        const span = document.createElement(part.added ? 'ins' : part.removed ? 'del' : 'span')
        span.textContent = part.value
        body.append(span)
      }
    })

    const modal = new Modal({
      title: t('Correction'),
      subtitle: this.labelText(fieldId),
      content,
      size: 'xl',
      actionBtnLabel: t('useCorrection'),
      actionBtnCb: () => {
        this.setFieldValue(fieldId, corrected)
        modal.close()
      },
      onClose: (dialog) => dialog.destroy(),
    })
    modal.open()
    return modal
  },

  // --- editor adapters ---

  /**
   * Register a third party editor adapter. Registered adapters are consulted
   * before the built-in CKEditor adapter, so editors like django-editor-js can
   * coexist with CKEditor on the same form. See `CKEditorAdapter` for the
   * adapter contract.
   */
  registerEditorAdapter (adapter) {
    if (adapter && !this.editorAdapters.includes(adapter)) this.editorAdapters.push(adapter)
    return this
  },

  /**
   * Adapter wrapping the legacy `*Hook` overrides, if any is defined. It is
   * placed at the head of the chain (highest priority) so existing projects
   * keep working unchanged, while still falling through to registered adapters
   * and CKEditor for fields the hooks don't own.
   */
  getLegacyHookAdapter () {
    if (!this.getEditorFieldsHook && !this.getEditorFieldValueHook && !this.setEditorFieldValueHook && !this.setEditorFieldCorrectHook) {
      return null
    }
    return {
      name: 'legacy-hooks',
      getFields: () => (this.getEditorFieldsHook ? this.getEditorFieldsHook() || [] : []),
      getValue: (fieldId) => (this.getEditorFieldValueHook ? this.getEditorFieldValueHook(fieldId) : undefined),
      setValue: (fieldId, value) => (this.setEditorFieldValueHook ? this.setEditorFieldValueHook(fieldId, value) : false),
      setCorrect: (fieldId, mark) => (this.setEditorFieldCorrectHook ? this.setEditorFieldCorrectHook(fieldId, mark) : false),
    }
  },

  // Effective adapter chain: legacy hooks (if any) -> registered adapters -> CKEditor
  getEditorAdapters () {
    const legacy = this.getLegacyHookAdapter()
    return [...(legacy ? [legacy] : []), ...this.editorAdapters, CKEditorAdapter]
  },

  /** The ids of the editor fields, asked to the adapters each time (editors start late). */
  get editorFields () {
    return this.getEditorFields()
  },

  /**
   * Editor-aware text accessor: returns the textual content of a field, using
   * the editor adapter when the field is managed by one, falling back to the
   * raw input value otherwise. Returns '' when empty. This matters for rich
   * editors (e.g. Editor.js) whose underlying input holds a non-empty wrapper
   * (JSON, "null", ...) even when the editor is visually empty.
   */
  fieldText (fieldId) {
    if (this.getEditorFields().includes(fieldId)) {
      const value = this.getEditorFieldValue(fieldId)
      return value === undefined || value === null ? '' : String(value)
    }
    return byId(fieldId)?.value || ''
  },

  // Get editor fields, a list of (unique) field ids
  getEditorFields () {
    const ids = []
    for (const adapter of this.getEditorAdapters()) {
      try {
        ids.push(...(adapter.getFields() || []))
      } catch (error) {
        console.error(`Baton: the ${adapter.name || 'editor'} adapter failed`, error)
      }
    }
    return [...new Set(ids)]
  },

  // Given a field id return the field value and null or undefined if field id is not an editor field
  getEditorFieldValue (fieldId) {
    for (const adapter of this.getEditorAdapters()) {
      const value = adapter.getValue(fieldId)
      if (value !== undefined && value !== null) return value
    }
    return undefined
  },

  // Given a field id and a new value should set the editor field value if it exists and return true, false otherwise
  setEditorFieldValue (fieldId, value) {
    return this.getEditorAdapters().some((adapter) => adapter.setValue(fieldId, value))
  },

  // Given a field id should render the given icon (an Element) to indicate the field is correct if it exists and return true, false otherwise
  setEditorFieldCorrect (fieldId, mark) {
    return this.getEditorAdapters().some((adapter) => adapter.setCorrect(fieldId, mark))
  },

  // Given a field id return the element wrapping its editor, null if not an editor field or the adapter does not tell
  getEditorFieldWidget (fieldId) {
    for (const adapter of this.getEditorAdapters()) {
      const widget = adapter.getWidget ? adapter.getWidget(fieldId) : null
      if (widget) return widget
    }
    return null
  },

  // Given a field id return the row under its editor, null if not an editor field or the adapter does not tell
  getEditorFieldFooter (fieldId) {
    for (const adapter of this.getEditorAdapters()) {
      const footer = adapter.getFooter ? adapter.getFooter(fieldId) : null
      if (footer) return footer
    }
    return null
  },
}

export default AI
