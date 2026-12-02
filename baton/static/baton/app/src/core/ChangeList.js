import $ from 'jquery'
import Translator from './i18n'
import Modal from './Modal'
import breakpoints from './Breakpoints'
import ChangeListSortable from './ChangeListSortable'

const ChangeList = {
  /**
   * ChangeList component
   *
   * Filtering stuff
   */
  init: function (opts) {
    this._filtersDiv = $('#changelist-filter')
    this.t = new Translator($('html').attr('lang'))
    this.filtersForm = opts.changelistFiltersForm
    this.filtersInModal = opts.changelistFiltersInModal
    this.filtersAlwaysOpen = opts.changelistFiltersAlwaysOpen
    // without the filters form the dropdown filters navigate on change. Delegated, because
    // the filters can be moved into a modal
    $(document).on('change', 'select[data-baton-dropdown-filter]', function () {
      window.location = window.location.pathname + $(this).val()
    })
    this.initTemplates()
    this.initSearch()
    this.wrapToplinks()
    this.enhancePagination()
    this.initControls()
    this.initColumnsVisibility()
    this.initPageSize()
    ChangeListSortable.init()
    if (this._filtersDiv.length) {
      const self = this
      setTimeout(function () {
        self.activate()
      }, 200) // select2
      this.fixRangeFilter()
    }
  },
  initSearch: function () {
    const input = $('#changelist-search #searchbar')
    if (!input.length) return

    const label = $('#changelist-search label[for="searchbar"]')
    const wrapper = $('<div />', { class: 'baton-search-input' }).insertBefore(input)
    // Preserve Django's accessible label and make the existing lens part of the field.
    wrapper.append(label, input)

    const fieldsEl = document.getElementById('baton-search-fields')
    if (!fieldsEl) return
    let fields
    try {
      fields = JSON.parse(fieldsEl.textContent)
    } catch (e) {
      return
    }
    if (!Array.isArray(fields) || !fields.length) return

    const description = this.t.get('searchFields') + ': ' + fields.join(', ')
    const descriptionId = 'baton-search-fields-description'
    const help = $('<span />', { id: descriptionId, class: 'visually-hidden' }).text(description)
    const describedBy = (input.attr('aria-describedby') || '').split(/\s+/).filter(Boolean)
    input.attr('aria-describedby', [...describedBy, descriptionId].join(' '))
    const info = $('<button />', {
      type: 'button',
      class: 'baton-search-info',
      title: description,
      'aria-label': description,
    }).html('<i class="material-symbols-outlined" aria-hidden="true">info</i>')
    input.closest('form').find('[type=submit]').first().after(info, help)
  },
  enhancePagination: function () {
    const paginator = $('.paginator')
    const currentPageEl = paginator.find('.this-page')
    if (!paginator.length || !currentPageEl.length) {
      return
    }

    const currentPage = parseInt(currentPageEl.text())
    const pageLinks = paginator.children('a:not(.showall), span')
    const lastPage = parseInt(pageLinks.last().text())

    const buildNavLink = function (page, icon) {
      const url = new URL(location.href)
      url.searchParams.set('p', page)
      return $('<a />', { class: 'paginator-nav', href: url.href }).html(
        '<i class="material-symbols-outlined">' + icon + '</i>'
      )
    }

    if (currentPage > 1) {
      pageLinks.first().before(buildNavLink(currentPage - 1, 'chevron_left'))
    }
    if (currentPage < lastPage) {
      pageLinks.last().after(buildNavLink(currentPage + 1, 'chevron_right'))
    }
  },
  initPageSize: function () {
    const choicesEl = document.getElementById('baton-page-size-choices')
    const currentEl = document.getElementById('baton-page-size-current')
    const canShowAllEl = document.getElementById('baton-page-size-can-show-all')
    const showAllEl = document.getElementById('baton-page-size-show-all')
    const paginator = $('.paginator')
    if (!choicesEl || !currentEl || !canShowAllEl || !showAllEl || !paginator.length) {
      return
    }

    let choices
    let current
    let canShowAll
    let showAll
    try {
      choices = JSON.parse(choicesEl.textContent)
      current = JSON.parse(currentEl.textContent)
      canShowAll = JSON.parse(canShowAllEl.textContent)
      showAll = JSON.parse(showAllEl.textContent)
    } catch (e) {
      return
    }

    if (!Array.isArray(choices) || !choices.length) {
      return
    }

    const select = $('<select />', { class: 'paginator-page-size' }).on('change', function () {
      const url = new URL(location.href)
      url.searchParams.delete('p')
      if (this.value === 'all') {
        url.searchParams.delete('ps')
        url.searchParams.set('all', '')
      } else {
        url.searchParams.set('ps', this.value)
        url.searchParams.delete('all')
      }
      location.href = url.href
    })

    choices.forEach((choice) => {
      select.append($('<option />', { value: choice, selected: !showAll && choice === current }).text(choice))
    })
    if (canShowAll) {
      select.append($('<option />', { value: 'all', selected: showAll }).text(this.t.get('showAll')))
      paginator.children('.showall').remove()
    }

    const wrapper = $('<label />', { class: 'paginator-page-size-wrapper' })
      .append($('<span />').text(this.t.get('rowsPerPage')))
      .append(select)

    paginator.prepend(wrapper)
  },
  initControls: function () {
    const form = $('#changelist-form')
    if (!form.length) return

    const controls = $('<div />', { class: 'changelist-controls' }).prependTo(form)
    // Keep the action form and its inputs intact: Django binds the selection counter
    // and bulk actions to them. Only the first (top) action bar belongs here.
    form.children('.actions').first().appendTo(controls)
    controls.append($('<div />', { class: 'changelist-tools' }))
  },
  initColumnsVisibility: function () {
    const table = $('#result_list')
    if (!table.length) {
      return
    }

    // the user's choices, column key -> hidden. The columns without a choice follow the
    // ModelAdmin, which can hide some by default (baton_cl_hidden_columns)
    const storageKey = 'baton-hidden-columns:' + location.pathname
    let choices
    try {
      choices = JSON.parse(localStorage.getItem(storageKey)) || {}
    } catch (e) {
      choices = {}
    }
    if (Array.isArray(choices)) {
      // the old format, the list of the hidden columns
      choices = choices.reduce((acc, key) => Object.assign(acc, { [key]: true }), {})
    }

    let defaultHidden = []
    const defaultHiddenEl = document.getElementById('baton-hidden-columns')
    if (defaultHiddenEl) {
      try {
        defaultHidden = JSON.parse(defaultHiddenEl.textContent)
      } catch (e) {
        defaultHidden = []
      }
    }

    const isDefaultHidden = (key) => defaultHidden.indexOf(key) !== -1
    const isHidden = (key) =>
      Object.prototype.hasOwnProperty.call(choices, key) ? choices[key] : isDefaultHidden(key)

    const applyHidden = function (key, isHidden) {
      $('#result_list .column-' + key + ', #result_list .field-' + key).toggleClass('col-hidden', isHidden)
    }

    const firstRow = table.find('tbody tr').first()
    const columns = []
    table.find('thead th').each(function () {
      const match = /(?:^|\s)column-(\S+)/.exec($(this).attr('class') || '')
      if (!match) {
        return
      }
      const key = match[1]
      const isLinkColumn = firstRow.find('.field-' + key).first().children('a').length > 0
      if (!isLinkColumn) {
        columns.push({ key: key, label: $(this).find('.text').text().trim() })
      }
    })

    if (!columns.length) {
      return
    }

    columns.forEach((col) => applyHidden(col.key, isHidden(col.key)))

    const list = $('<div />', { class: 'columns-toggle-list' })
    columns.forEach((col) => {
      const id = 'column-toggle-' + col.key
      const checkbox = $('<input />', { type: 'checkbox', id: id })
        .prop('checked', !isHidden(col.key))
        .on('change', function () {
          const hide = !this.checked
          applyHidden(col.key, hide)
          // a choice equal to the default is dropped, so that the column follows the default if it changes
          if (hide === isDefaultHidden(col.key)) {
            delete choices[col.key]
          } else {
            choices[col.key] = hide
          }
          localStorage.setItem(storageKey, JSON.stringify(choices))
        })
      list.append(
        $('<label />', { class: 'columns-toggle-item', for: id }).append(checkbox).append($('<span />').text(col.label))
      )
    })

    const modal = new Modal({
      title: this.t.get('columns'),
      content: list,
      size: 'sm',
      hideFooter: true,
    })

    const toggler = $('<button />', {
      class: 'changelist-columns-toggler',
      type: 'button',
    })
      .html('<i class="material-symbols-outlined">view_column</i> <span>' + this.t.get('columns') + '</span>')
      .on('click', () => modal.open())

    $('#changelist-form .changelist-tools').append(toggler)
  },
  wrapToplinks: function () {
    const toplinks = $('.changelist-form-container .toplinks')
    if (toplinks.length && !toplinks.parent().hasClass('xfull')) {
      toplinks.wrap($('<div />', { class: 'xfull' }))
    }
  },
  activate: function () {
    if ($('.changelist-form-container').length) {
      // django >= 3.1
      $('#changelist-filter').appendTo($('.changelist-form-container'))
    }
    let isModal = false
    if (this.filtersAlwaysOpen) {
      $(document.body).addClass('changelist-filter-active changelist-filter-always-open')
    } else {
      // filters active?
      const _activeFilters = /__[^=]+=/.test(location.search)
      const _filtersToggler = $('<button />', {
        type: 'button',
        class: 'changelist-filter-toggler' + (_activeFilters ? ' active' : ''),
      }).html('<i class="material-symbols-outlined">filter_alt</i> <span>' + this.t.get('filter') + '</span>')

      if (this.filtersInModal || parseInt($(window).width()) < breakpoints.lg) {
        const self = this
        isModal = true
        // wait for filters used js to exec
        $('#changelist-filter').prop('id', 'changelist-filter-modal')
        const titleEl = $('#changelist-filter-modal > h2')
        const title = titleEl.html()
        titleEl.remove()
        const content = $('#changelist-filter-modal')
        // remove from dom
        this.modal = new Modal({
          title,
          content,
          size: 'md',
          hideFooter: !this.filtersForm,
          actionBtnLabel: this.t.get('filter'),
          actionBtnCb: function () {
            self.filter(content)
          },
        })
        _filtersToggler.on('click', () => {
          self.modal.open()
        })
      } else {
        _filtersToggler.on('click', () => {
          $(document.body).toggleClass('changelist-filter-active')
          if (parseInt(this._filtersDiv.css('max-width')) === 100) {
            // diff between mobile and lg
            $('html,body').animate({
              scrollTop: this._filtersDiv.offset().top,
            })
          }
        })
      }
      $('#changelist-form .changelist-tools').append(_filtersToggler)
    }

    if (!isModal && this.filtersForm) {
      // add filters button
      const btn = $('<a />', { class: 'btn btn-primary' })
        .html(this.t.get('filter'))
        .on('click', () => this.filter($('#changelist-filter')))
      $('#changelist-filter').append($('<div />', { class: 'text-center mb-3' }).append(btn))
    }
  },
  getDropdownParams: function (dropdown) {
    // every option url carries all the active filters. The param names whose value differs between
    // the options are the ones this dropdown controls, the others belong to other filters.
    // Parsed with URLSearchParams: an option can carry several params
    // (e.g. date filters set both __gte and __lt)
    const parse = (query) => new URLSearchParams(query.replace(/^\?/, ''))
    const optionsParams = $(dropdown)
      .find('option')
      .toArray()
      .map((o) => parse($(o).attr('value')))
    const allParamNames = new Set(optionsParams.flatMap((params) => [...params.keys()]))
    const controlledParamNames = [...allParamNames].filter(
      (name) => new Set(optionsParams.map((params) => params.get(name))).size > 1
    )
    const selectedOptionParams = parse($(dropdown).val())
    return {
      controlledParamNames,
      selectedParams: controlledParamNames
        .filter((name) => selectedOptionParams.has(name))
        .map((name) => [name, selectedOptionParams.get(name)]),
    }
  },
  filter: function (wrapper) {
    const self = this

    // any multiple choice list? These cause a page reload on click, but at least we keep the values
    // issue #292
    const newUrl = new URL(location.href)

    const dropdowns = wrapper.find('select')
    const textInputs = wrapper.find('input').not('[type=hidden]')

    // the default option (e.g. "All") is a value too: remove the current value of every filter
    // dropdown first, then set the selected one
    const dropdownParams = dropdowns.toArray().map((el) => self.getDropdownParams(el))
    dropdownParams.forEach(({ controlledParamNames }) =>
      controlledParamNames.forEach((name) => newUrl.searchParams.delete(name))
    )
    const dropdownValues = dropdownParams.flatMap(({ selectedParams }) => selectedParams)

    const textInputValues = textInputs.toArray().map((el) => [el.name, el.value])

    // an emptied text input clears its filter
    textInputValues.forEach(([name, value]) => {
      if (name && !String(value).length) newUrl.searchParams.delete(name)
    })

    for (const [name, value] of [...textInputValues, ...dropdownValues]) {
      if (name && value && String(value).length) {
        newUrl.searchParams.set(name, String(value))
      }
    }

    location.href = newUrl.href
  },
  initTemplates: function () {
    const positionMap = {
      above: 'before',
      below: 'after',
      top: 'prepend',
      bottom: 'append',
    }

    $('template[data-type=include]').each(function (index, template) {
      const position = positionMap[$(template).attr('data-position')]
      if (position !== undefined) {
        const el = $('#changelist-form')
        el[position]($(template).html())
      } else {
        console.error('Baton: wrong changelist include position detected')
      }
    })

    $('template[data-type=filters-include]').each(function (_, template) {
      const position = positionMap[$(template).attr('data-position')]
      if (position !== undefined && position !== 'before' && position !== 'after') {
        if (position === 'prepend' && $('#changelist-filter-clear').length) {
          $('#changelist-filter-clear').after($(template).html())
        } else if (position === 'prepend' && $('#changelist-filter > h2').length) {
          $('#changelist-filter > h2').after($(template).html())
        } else {
          const el = $('#changelist-filter')
          el[position]($(template).html())
        }
      } else {
        console.error('Baton: wrong changelist filters include position detected')
      }
    })

    $('template#template-cl-object-tools').each(function (_, template) {
      const position = $(template).attr('data-position') === 'right' ? 'append' : 'prepend'
      const el = $('ul.object-tools')
      el[position]($(template).html())
    })

    $('template[data-type=attributes]').each(function (_, template) {
      try {
        const data = JSON.parse($(template).html())

        for (const key in data) {
          // eslint-disable-next-line no-prototype-builtins
          if (data.hasOwnProperty(key)) {
            let selector
            let getParent = 'tr'
            if (data[key].selector) {
              selector = data[key].selector
              delete data[key].selector
            } else {
              selector = '#result_list tr input[name=_selected_action][value=' + key + ']'
            }
            if (data[key].getParent !== undefined) {
              getParent = data[key].getParent
              delete data[key].getParent
            }

            const el = getParent ? $(selector).parents(getParent) : $(selector)
            el.attr(data[key])
          }
        }
      } catch (e) {
        console.error(e)
      }
    })
  },
  fixRangeFilter: function () {
    if (this.filtersForm) {
      // the range filters are applied by the filters form button, their own forms are never submitted
      $('.admindatefilter .controls').remove()
      $('.admindatefilter form').on('submit', function (e) {
        e.preventDefault()
      })
    }
  },
}

export default ChangeList
