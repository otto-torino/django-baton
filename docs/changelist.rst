Changelist
==========

The list: the search above it, the filters in a drawer (the button "Filters", with the count of the active ones), the active filters as chips that remove them, a bar for the bulk actions while rows are selected, the yes / no values as icons, the pagination with the choice of the page size. The search field says, on hover, in which fields it looks (the ``search_fields`` of the admin, by their names: "Author › Last name").

.. image:: screenshots/filters-light.png
   :alt: The filters drawer

List Filters
------------

Long filters (more than 8 choices) become a select by themselves. Baton also has the following filters.

Input filters
^^^^^^^^^^^^^

A text field:

.. code-block:: python

    from baton.admin import InputFilter


    class TitleFilter(InputFilter):
        parameter_name = "title"
        title = "title"

        def queryset(self, request, queryset):
            if self.value() is not None:
                return queryset.filter(title__icontains=self.value())

Dropdown filters
^^^^^^^^^^^^^^^^

A select whatever the number of choices:

.. list-table::
   :header-rows: 1

   * - Django
     - Baton
   * - ``SimpleListFilter``
     - ``SimpleDropdownFilter``
   * - ``AllValuesFieldListFilter``
     - ``DropdownFilter``
   * - ``ChoicesFieldListFilter``
     - ``ChoicesDropdownFilter``
   * - ``RelatedFieldListFilter``
     - ``RelatedDropdownFilter``
   * - ``RelatedOnlyFieldListFilter``
     - ``RelatedOnlyDropdownFilter``

.. code-block:: python

    from baton.admin import ChoicesDropdownFilter, RelatedDropdownFilter

    list_filter = (("status", ChoicesDropdownFilter), ("category", RelatedDropdownFilter))

Multiple choice filters
^^^^^^^^^^^^^^^^^^^^^^^

A list of checkboxes:

.. code-block:: python

    from baton.admin import MultipleChoiceListFilter


    class StatusFilter(MultipleChoiceListFilter):
        title = "status"
        parameter_name = "status__in"

        def lookups(self, request, model_admin):
            return News.Status.choices

Columns and Page Size
---------------------

- The button "Columns" hides and shows the columns of the list; the browser remembers the choice. ``baton_cl_hidden_columns = ("datetime",)`` hides some at first.
- ``BatonListPerPageMixin`` lets the user choose the page size among ``list_per_page_choices``:

  .. code-block:: python

      from baton.admin import BatonListPerPageMixin


      class NewsAdmin(BatonListPerPageMixin, admin.ModelAdmin):
          list_per_page = 20
          list_per_page_choices = [20, 50, 100]

  The choice is the ``ps`` parameter of the URL, taken only when it is one of the choices; put ``list_per_page`` among them, as it is the size of the first page. "Show all" of Django still works. An admin that has its own ``get_changelist`` returns ``baton.admin.BatonChangeList`` (or a subclass of it).

Changelist Includes
-------------------

Templates of your own in the list, with the context of the changelist:

.. code-block:: python

    class NewsAdmin(admin.ModelAdmin):
        baton_cl_includes = [
            ("news/admin_cl_top.html", "top"),        # in the list, at the top
            ("news/admin_cl_below.html", "below"),    # below the list
        ]  # positions: top, bottom, above, below
        baton_cl_filters_includes = [
            ("news/admin_filters_top.html", "top"),   # in the filters drawer: top, bottom
        ]
        baton_cl_object_tools_include = ("news/admin_cl_tools.html", "left")  # an <li> of the tools: left, right

Changelist Row Attributes
-------------------------

``baton_cl_rows_attributes(request, cl)`` returns a JSON object of HTML attributes for rows (or other elements) of the list; the keys are the primary keys of the objects:

.. code-block:: python

    import json


    class NewsAdmin(admin.ModelAdmin):
        def baton_cl_rows_attributes(self, request, cl):
            data = {}
            for news in cl.queryset.filter(published=False):
                data[news.pk] = {"class": "row-warning", "title": "Not published yet"}
            return json.dumps(data)

- ``class`` adds classes: ``row-success``, ``row-info``, ``row-warning``, ``row-danger`` color the row (Baton 5's ``table-*`` classes still work).
- By default the attributes go to the row of the object, found by its checkbox of the actions: a list without ``actions`` has none, so give it a ``selector``.
- ``selector`` finds other elements (a CSS selector, e.g. ``".field-status"``), ``getParent`` the parent of each to change (default ``tr``, ``False`` for the element itself). The other keys are attributes.

Sortable Changelist
-------------------

Order the rows by dragging them, for a model ordered by an integer field:

.. code-block:: python

    from baton.admin import BatonSortableMixin


    class CategoryAdmin(BatonSortableMixin, admin.ModelAdmin):  # the mixin first
        list_display = ("name", "position")
        sortable_field = "position"

- The column of the field becomes a handle, with its value; without the field in ``list_display`` the handle is the first column. Its header orders the list by the field.
- Drag the row, or use the arrow keys on its handle. The order is saved at once, with ``bulk_update`` (no ``save()`` nor signals for the reordered objects): every object gets its number again, from 1, without gaps.
- The rows can be dragged while the list is ordered by the field, ascending. Ordered by another column, the handles are off and a notice above the list offers to order it by the field. With filters, a search or pages, the visible rows swap their places.
- With unsaved changes in ``list_editable``, a drop is undone with a warning: the reload after the save would lose them.
- The field is read only in the form, new objects go to the end, and it cannot be in ``list_editable``. Users without the change permission see the values only.
- System checks: ``baton.E001`` when ``sortable_field`` is not a field of the model, ``baton.E002`` when it is in ``list_editable``, ``baton.W001`` when the admin (or the model) is not ordered by it.
