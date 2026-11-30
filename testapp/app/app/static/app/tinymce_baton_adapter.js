/**
 * An example of an editor adapter: TinyMCE takes part in Baton AI
 * (corrections, translations, summaries) through it.
 *
 * Loaded by the Media of the admins that use TinyMCE (see CategoryAdmin), after
 * Baton: a static file, not an inline script, so that a Content Security
 * Policy allows it. django-editor-js needs nothing like this: it brings its own.
 */
(function () {
  'use strict'

  const editor = (fieldId) => (window.tinyMCE ? window.tinyMCE.get(fieldId) : null)

  window.Baton.AI.registerEditorAdapter({
    name: 'tinymce',
    // the ids of the fields TinyMCE manages
    getFields: () => (window.tinyMCE ? window.tinyMCE.get().map((instance) => instance.id) : []),
    // the value of a field, undefined if TinyMCE does not manage it
    getValue: (fieldId) => editor(fieldId)?.getContent(),
    // sets the value of a field: true if TinyMCE manages it, false otherwise
    setValue: (fieldId, value) => {
      if (!editor(fieldId)) return false
      editor(fieldId).setContent(value)
      return true
    },
    // shows the check mark (an Element) of a field found correct: true if handled
    setCorrect: (fieldId, mark) => {
      if (!editor(fieldId)) return false
      document.getElementById(fieldId).parentElement.after(mark)
      return true
    },
    // the editor as a whole: the buttons of the field go after it
    getWidget: (fieldId) => (editor(fieldId) ? editor(fieldId).getContainer() : null),
  })
})()
