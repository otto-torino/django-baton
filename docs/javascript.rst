JavaScript
==========

Baton loads one script in the ``<head>``: ``window.Baton`` exists right away, so the scripts of a project (in the ``extrahead`` block, or in the ``Media`` of an admin) configure it, and Baton starts by itself once the page is parsed.

Events
------

Register a callback with ``Baton.Dispatcher.register(event, callback)``: the callback gets the data of the event. ``register`` returns a function that removes the callback (as ``Baton.Dispatcher.unregister(event, callback)`` does). The one-off events, ``onReady``, ``onMenuReady`` and ``onTabsReady``, also call at once a callback registered after them; the others reach only the callbacks registered before they happen.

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

Two events on ``document`` too: ``baton:theme`` when the theme changes (``event.detail.theme``, ``light`` or ``dark``) and ``baton:pinned`` when the pinned pages change.

Page Detection
--------------

``Baton.page()`` returns the type of the page: ``dashboard``, ``app_index``, ``changelist``, ``add_form``, ``change_form``, ``changehistory``, ``delete_confirmation``, ``login``, ``logout``, ``password_change``, ``password_change_success``, ``admindocs`` or ``default``. ``Baton.detectPageHook = (detect) => ...`` gives a type to pages of your own.

Toasts
------

``Baton.notify(level, message, { timeout })``, with ``level`` among ``debug``, ``info``, ``success``, ``warning``, ``error``; the message is text, not HTML, and it returns the toast.

- Success, info and debug toasts go away after 5 seconds, not while the pointer or the focus is on them; warnings and errors stay until closed. ``timeout`` changes the time, in milliseconds (``0``: until closed).
- The toasts sit at the bottom right, above the save bar of a change form.
- The messages of Django become toasts too with ``MESSAGES_TOASTS`` (see :doc:`configuration`).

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

Change Form
-----------

``Baton.changeForm.hasUnsavedChanges()`` tells whether the change form has changes not saved yet, the ones the save bar marks. ``Baton.changeForm.leave(url)`` goes to another page without the warning of the browser (``CONFIRM_UNSAVED_CHANGES``): for a link of your own that asks first, with words of its own, and then leaves.

.. code-block:: js

    link.addEventListener('click', (event) => {
      if (!Baton.changeForm.hasUnsavedChanges()) return
      event.preventDefault()
      new Baton.Modal({
        title: 'Unsaved changes',
        content: '<p>Going on, the changes of this page are lost.</p>',
        actionBtnLabel: 'Go on without saving',
        actionBtnCb: () => Baton.changeForm.leave(link.href),
        size: 'sm',
      }).open()
    })

Command Palette
---------------

``Baton.palette.register({ label, url, group, detail, keywords })`` adds an item to the command palette, or ``action: () => ...`` instead of ``url``.

Icons
-----

``Baton.icon('name', 'classes')`` returns the svg of a `Lucide <https://lucide.dev/icons/>`_ icon among the ones Baton bundles.

Translations
------------

``Baton.translations = { key: 'text' }`` replaces a string of Baton's JS (see ``baton/i18n.py`` for the keys). By language, as in Baton 5, works too: ``{ it: { close: 'Chiudi' }, en: { ... } }``, for the language of the page (or its base language: ``it`` for ``it-ch``).
