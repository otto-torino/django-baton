/**
 * Baton, entry point.
 *
 * Loaded as a classic script in the <head>: window.Baton exists right away, so
 * the inline scripts of a project can configure it (hooks, translations,
 * listeners), and Baton starts by itself once the document is parsed, reading
 * its configuration from json_script#baton-config.
 */
import './styles/baton.css'

import AI from './ai'
import { controller, mount, setContext } from './core/controllers'
import Dispatcher from './core/dispatcher'
import { $, $$, jsonScript } from './core/dom'
import { icon } from './core/icons'
import { t } from './core/i18n'
import Modal from './core/modal'
import detectPage from './core/page'
import theme from './core/theme'
import { notify } from './core/toasts'

import './controllers/ui'
import './controllers/shell'
import { renderPersonal } from './controllers/personal'
import './controllers/language-switcher'
import './controllers/changelist'
import './controllers/sortable'
import './controllers/form'
import './controllers/inlines'
import './controllers/messages'
import './controllers/image-input'
import './controllers/theme-field'
import { placeModelSwitcher } from './controllers/model-switcher'
import { palette } from './controllers/palette'

const Baton = Object.assign(window.Baton || {}, {
  revision: BATON_REVISION,
  initialized: false,
  config: {},
  Dispatcher,
  AI,
  // a dialog: new Baton.Modal({ title, content, actionBtnLabel, actionBtnCb… }).open()
  Modal,
  theme,
  t,
  icon,
  controller,
  mount,
  dom: { $, $$ },
  // a toast for the outcome of a request, as the ones of the admin messages
  notify,
  // the command palette: Baton.palette.register({ label, url | action, … })
  palette,
  // the pinned and recent pages, drawn by admin/base.html as soon as their place is parsed
  personal: { render: renderPersonal },
  // the switch between the models of an app, placed by baton/model_switcher.html as soon as it is parsed
  modelSwitcher: { place: placeModelSwitcher },

  page () {
    return detectPage()
  },

  init (config = jsonScript('baton-config', {})) {
    if (this.initialized) return
    this.initialized = true
    this.config = config

    const page = this.detectPageHook ? this.detectPageHook(detectPage) : detectPage()
    this.currentPage = page
    document.body.classList.add(`page-${page}`)

    theme.init(config)
    setContext({ config, page, t, Dispatcher })
    // before the controllers: the AI image inputs use it
    try {
      AI.init(config, page)
    } catch (error) {
      console.error('Baton: the AI tools failed', error)
    }
    mount(document)

    // markup added later (a new inline row) gets its behaviour too
    document.addEventListener('formset:added', (event) => mount(event.target))

    document.body.classList.add('baton-ready')
    Dispatcher.emit('onReady', { page }, { sticky: true })
  },
})

window.Baton = Baton

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => Baton.init())
} else {
  Baton.init()
}
