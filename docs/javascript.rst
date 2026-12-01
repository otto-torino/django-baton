JavaScript
==========

Baton loads one script in the ``<head>``: ``window.Baton`` exists right away, so the scripts of a project (in the ``extrahead`` block, or in the ``Media`` of an admin) configure it, and Baton starts by itself once the page is parsed.

Events
------

Register a callback with ``Baton.Dispatcher.register(event, callback)``: the callback gets the data of the event; registered after its event ran, it is called at once.

.. list-table::
   :header-rows: 1
   :widths: 30 45 25

   * - Event
     - When
     - Data
   * - ``onReady``
     - Baton is ready
     - ``{ page }``
   * - ``onMenuReady``
     - the menu is ready
     -
   * - ``onTabsReady``
     - the tabs of the form are ready
     - ``{ tabs }``
   * - ``onTabChanged``
     - a tab is shown
     - ``{ tabId, panel }``
   * - ``onSidebarToggle``
     - the sidebar collapses or expands
     - ``{ collapsed }``
   * - ``onPinnedChange``
     - a page is pinned or unpinned
     - ``{ pinned }``
   * - ``onPaletteOpen``, ``onPaletteRun``
     - the palette opens, runs an item
     -

.. code-block:: js

    Baton.Dispatcher.register('onReady', ({ page }) => {
      if (page === 'change_form') console.log('a change form')
    })

Page Detection
--------------

``Baton.page()`` returns the type of the page: ``dashboard``, ``app_index``, ``changelist``, ``add_form``, ``change_form``, ``changehistory``, ``delete_confirmation``, ``login``, ``logout``, ``password_change``, ``password_change_success``, ``admindocs`` or ``default``. ``Baton.detectPageHook = (detect) => ...`` gives a type to pages of your own.

Toasts
------

``Baton.notify(level, message)``, with ``level`` among ``debug``, ``info``, ``success``, ``warning``, ``error``; it returns the toast.

Dialogs
-------

``Baton.Modal`` is a native ``<dialog>``:

.. code-block:: js

    const modal = new Baton.Modal({
      title: 'Export',
      content: '<p>Export the selected rows?</p>',  // or url: '/admin/export/'
      actionBtnLabel: 'Export',
      actionBtnCb: (event, modal) => { /* ... */ modal.close() },
      size: 'md',  // sm, md, lg, xl
    })
    modal.open()

Command Palette
---------------

``Baton.palette.register({ label, url, group, detail, keywords })`` adds an item to the command palette, or ``action: () => ...`` instead of ``url``.

Icons
-----

``Baton.icon('name', 'classes')`` returns the svg of a `Lucide <https://lucide.dev/icons/>`_ icon among the ones Baton bundles.

Translations
------------

``Baton.translations = { key: 'text' }`` replaces a string of Baton's JS (see ``baton/i18n.py`` for the keys).
