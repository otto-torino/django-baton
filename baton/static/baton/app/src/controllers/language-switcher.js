import { controller } from '../core/controllers'

// The language form submits as soon as a language is chosen.
controller('language-switcher', (form) => {
  form.querySelector('select')?.addEventListener('change', () => form.requestSubmit())
})
