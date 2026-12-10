from __future__ import annotations

import json
from urllib.parse import parse_qsl
from typing import TYPE_CHECKING, Any, Callable, Iterable, Iterator, cast

from django.contrib import admin, messages
from django.contrib.admin.filters import (
    DateFieldListFilter,
    FieldListFilter,
    SimpleListFilter,
    AllValuesFieldListFilter,
    ChoicesFieldListFilter,
    RelatedFieldListFilter,
    RelatedOnlyFieldListFilter
)
from django.contrib.admin.models import LogEntry
from django.contrib.admin.views.main import ALL_VAR, ORDER_VAR, ChangeList
from django.contrib.auth import get_user_model
from django.core import checks
from django.core.exceptions import FieldDoesNotExist, PermissionDenied
from django.db import transaction
from django.db.models import Max, Model, QuerySet
from django.forms import Form
from django.http import HttpRequest, HttpResponseBase, HttpResponseNotAllowed, JsonResponse
from django.urls import URLPattern, path
from django.utils.functional import Promise
from django.apps import apps as django_apps
from django.utils.html import format_html, format_html_join
from django.utils.text import capfirst
from django import forms
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from .icons import render_icon
from .models import BatonTheme
from .theme import clean as clean_theme, settings_theme

if TYPE_CHECKING:
    from django_stubs_ext import StrOrPromise


class InputFilter(admin.SimpleListFilter):
    template = 'baton/filters/input_filter.html'

    def lookups(
        self, request: HttpRequest, model_admin: admin.ModelAdmin[Any]
    ) -> Iterable[tuple[str, str]] | None:
        # Dummy, required to show the filter.
        return (('all', 'All'),)

    def choices(self, changelist: ChangeList) -> Iterator[Any]:
        # Grab only the "all" option.
        all_choice = cast("dict[str, Any]", next(super(InputFilter, self).choices(changelist)))
        # the params of the page but this filter's, kept by its form as hidden
        # fields: Django's query string of "all" (the other filters, the
        # search, the order, _popup and _to_field), a pair for each value
        all_choice['query_parts'] = [
            (k, v)
            for k, v in parse_qsl(all_choice['query_string'].lstrip('?'), keep_blank_values=True)
            if k != self.parameter_name
        ]
        yield all_choice


class SimpleDropdownFilter(SimpleListFilter):
    template = 'baton/filters/dropdown_filter.html'


class DropdownFilter(AllValuesFieldListFilter):
    template = 'baton/filters/dropdown_filter.html'


class ChoicesDropdownFilter(ChoicesFieldListFilter):
    template = 'baton/filters/dropdown_filter.html'


class RelatedDropdownFilter(RelatedFieldListFilter):
    template = 'baton/filters/dropdown_filter.html'


class RelatedOnlyDropdownFilter(RelatedOnlyFieldListFilter):
    template = 'baton/filters/dropdown_filter.html'


class MultipleChoiceListFilter(admin.SimpleListFilter):
    template = 'baton/filters/multiple_choice_filter.html'

    def lookups(
        self, request: HttpRequest, model_admin: admin.ModelAdmin[Any]
    ) -> Iterable[tuple[str, str]] | None:
        """
        Must be overridden to return a list of tuples (value, verbose value)
        """
        raise NotImplementedError(
            'The MultipleChoiceListFilter.lookups() method must be overridden to '
            'return a list of tuples (value, verbose value).'
        )

    def queryset(self, request: HttpRequest, queryset: QuerySet[Any]) -> QuerySet[Any] | None:
        param = cast(str, self.parameter_name)
        if request.GET.get(param):
            kwargs = {param: request.GET[param].split(',')}
            queryset = queryset.filter(**kwargs)
        return queryset

    def value_as_list(self) -> list[str]:
        value = self.value()
        return value.split(',') if value else []

    def choices(self, changelist: ChangeList) -> Iterator[Any]:
        param = cast(str, self.parameter_name)

        def amend_query_string(
            include: str | None = None, exclude: str | None = None
        ) -> str:
            selections = self.value_as_list()
            if include and include not in selections:
                selections.append(include)
            if exclude and exclude in selections:
                selections.remove(exclude)
            if selections:
                csv = ','.join(selections)
                return changelist.get_query_string({param: csv})
            else:
                return changelist.get_query_string(remove=[param])

        yield {
            'selected': self.value() is None,
            'query_string': changelist.get_query_string(remove=[param]),
            'display': 'All',
            'reset': True,
        }
        for lookup, title in self.lookup_choices:
            yield {
                'selected': str(lookup) in self.value_as_list(),
                'query_string': changelist.get_query_string({param: lookup}),
                'include_query_string': amend_query_string(include=str(lookup)),
                'exclude_query_string': amend_query_string(exclude=str(lookup)),
                'display': title,
            }

class BatonChangeList(ChangeList):
    def get_query_string(
        self,
        new_params: dict[str, Any] | None = None,
        remove: Iterable[str] | None = None,
    ) -> str:
        params_to_remove = list(remove or ())
        if (
            new_params is not None
            and ALL_VAR in new_params
            and new_params[ALL_VAR] is not None
        ):
            params_to_remove.append('ps')
        return super().get_query_string(new_params, params_to_remove)

    def get_filters_params(self, params: dict[str, str] | None = None) -> dict[str, str]:
        # 'ps' is not a model lookup: Django's ChangeList treats any unknown GET
        # param as a filter to apply to the queryset, so it must be excluded here
        # (like PAGE_VAR/ERROR_FLAG already are) or filtering blows up with a
        # FieldError as soon as it's present in the URL.
        lookup_params = super().get_filters_params(params)
        lookup_params.pop('ps', None)
        return lookup_params

    def get_results(self, request: HttpRequest) -> None:
        choices = getattr(self.model_admin, 'list_per_page_choices', None)
        if choices:
            try:
                page_size = int(request.GET.get('ps', ''))
            except (TypeError, ValueError):
                page_size = None
            if page_size is not None and page_size in choices:
                self.list_per_page = page_size
        super().get_results(request)


class BatonListPerPageMixin:
    """
    Opt-in mixin adding a "rows per page" choice to the changelist.

    Set ``list_per_page_choices`` on the ``ModelAdmin`` (e.g. ``[10, 25, 50, 100]``)
    to enable the selector. Leave it unset (``None``) to keep the default,
    unconfigurable Django behaviour.
    """

    list_per_page_choices: list[int] | None = None

    def get_changelist(self, request: HttpRequest, **kwargs: Any) -> type[ChangeList]:
        return BatonChangeList


class BatonSortableMixin:
    """
    Opt-in mixin ordering the changelist rows by dragging them.

    Set ``sortable_field`` on the ``ModelAdmin`` to the integer field the model is
    ordered by (e.g. ``"position"``). Its column becomes a handle with the value
    beside it, read only, and the field is read only in the form: the order
    changes only by dragging, and is saved as soon as a row is dropped. The rows
    can be dragged only while the changelist is ordered by that field,
    ascending; new objects go to the end of the list.
    """

    sortable_field: str | None = None
    # the name of the column of the handle in list_display
    sortable_column = 'baton_sortable_handle'

    model: type[Model]

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if self.sortable_field:
            # an attribute of the instance, so that every admin has the header of its field
            setattr(self, self.sortable_column, self._baton_sortable_column())

    def _baton_sortable_column(self) -> Callable[[Model], str]:
        field = cast(str, self.sortable_field)

        def column(obj: Model) -> str:
            return format_html(
                '<span class="flex items-center gap-2">'
                '<button type="button" class="baton-cl-sort-handle" data-pk="{}" aria-label="{}">{}</button>'
                '<span class="baton-cl-sort-value tabular-nums text-fg-subtle">{}</span></span>',
                obj.pk,
                _('Drag to reorder; use arrow keys to move'),
                render_icon('grip-vertical'),
                getattr(obj, field),
            )

        try:
            column.short_description = self.model._meta.get_field(field).verbose_name  # type: ignore[attr-defined, union-attr]
        except FieldDoesNotExist:
            column.short_description = field  # type: ignore[attr-defined]
        column.admin_order_field = field  # type: ignore[attr-defined]
        return column

    def check(self, **kwargs: Any) -> list[checks.CheckMessage]:
        errors = cast(list[checks.CheckMessage], super().check(**kwargs))  # type: ignore[misc]
        field = self.sortable_field
        if not field:
            return errors
        try:
            self.model._meta.get_field(field)
        except FieldDoesNotExist:
            return [*errors, checks.Error(
                "sortable_field '%s' is not a field of %s." % (field, self.model._meta.label),
                obj=self.__class__, id='baton.E001',
            )]
        if field in getattr(self, 'list_editable', ()):
            errors.append(checks.Error(
                "sortable_field '%s' cannot be in list_editable: it is set by dragging the rows." % field,
                obj=self.__class__, id='baton.E002',
            ))
        ordering = list(getattr(self, 'ordering', None) or self.model._meta.ordering or [])
        if not ordering or ordering[0] != field:
            errors.append(checks.Warning(
                "The changelist of %s is not ordered by sortable_field '%s': "
                "its rows can be dragged only when ordered by it." % (self.model._meta.label, field),
                obj=self.__class__, id='baton.W001',
            ))
        return errors

    def get_list_display(self, request: HttpRequest) -> Any:
        list_display = list(super().get_list_display(request))  # type: ignore[misc]
        field = self.sortable_field
        if not field:
            return list_display
        if field in list_display:
            return [self.sortable_column if name == field else name for name in list_display]
        return [self.sortable_column, *list_display]

    def get_readonly_fields(self, request: HttpRequest, obj: Model | None = None) -> Any:
        readonly = list(super().get_readonly_fields(request, obj))  # type: ignore[misc]
        if self.sortable_field and self.sortable_field not in readonly:
            readonly.append(self.sortable_field)
        return readonly

    def save_model(self, request: HttpRequest, obj: Model, form: Form, change: bool) -> None:
        field = self.sortable_field
        if field and not change:
            last = self.model._default_manager.aggregate(last=Max(field))['last']
            setattr(obj, field, (last or 0) + 1)
        super().save_model(request, obj, form, change)  # type: ignore[misc]

    def get_urls(self) -> list[URLPattern]:
        urls = cast(list[URLPattern], super().get_urls())  # type: ignore[misc]
        if not self.sortable_field:
            return urls
        opts = self.model._meta
        # before the URLs of the objects, which would take "reorder" for an id
        return [
            path(
                'reorder/',
                self.admin_site.admin_view(self.baton_reorder_view),  # type: ignore[attr-defined]
                name='%s_%s_baton_reorder' % (opts.app_label, opts.model_name),
            ),
            *urls,
        ]

    def _baton_sortable_ordering(self, request: HttpRequest) -> list[Any]:
        ordering = list(self.get_ordering(request) or self.model._meta.ordering or [])  # type: ignore[attr-defined]
        return [*ordering, 'pk']

    def baton_reorder_view(self, request: HttpRequest) -> HttpResponseBase:
        """Gives the rows of the page the places they had, in the order they were dropped in.

        The other rows (on other pages, filtered out, hidden by the queryset of the
        admin) keep their places; then all the rows are numbered from 1.
        """
        if request.method != 'POST':
            return HttpResponseNotAllowed(['POST'])
        if not self.has_change_permission(request):  # type: ignore[attr-defined]
            raise PermissionDenied
        try:
            order = json.loads(request.body)['order']
        except (ValueError, KeyError, TypeError):
            return JsonResponse({'error': _('The order is not valid.')}, status=400)
        if not isinstance(order, list) or not order:
            return JsonResponse({'error': _('The order is not valid.')}, status=400)
        order = [str(pk) for pk in order]
        if len(set(order)) != len(order):
            return JsonResponse({'error': _('The order is not valid.')}, status=400)

        field = cast(str, self.sortable_field)
        with transaction.atomic():
            objects = list(
                self.model._default_manager.select_for_update()
                .order_by(*self._baton_sortable_ordering(request))
                .only(field)
            )
            index = {str(obj.pk): i for i, obj in enumerate(objects)}
            if any(pk not in index for pk in order):
                return JsonResponse(
                    {'error': _('The list has changed in the meantime: reload the page.')},
                    status=400,
                )
            by_pk = {str(obj.pk): obj for obj in objects}
            for slot, pk in zip(sorted(index[pk] for pk in order), order):
                objects[slot] = by_pk[pk]
            changed = []
            for value, obj in enumerate(objects, start=1):
                if getattr(obj, field) != value:
                    setattr(obj, field, value)
                    changed.append(obj)
            self.model._default_manager.bulk_update(changed, [field])
        messages.success(request, _('The order has been saved.'))
        return JsonResponse({'ok': True})

    def baton_cl_sortable(self, request: HttpRequest, cl: ChangeList) -> dict[str, Any] | None:
        """The configuration of the dragging, for the changelist template."""
        field = self.sortable_field
        if not field:
            return None
        ordering = cl.get_ordering(request, cl.root_queryset)
        first = ordering[0] if ordering else None
        if isinstance(first, str):
            ordered = first == field
        else:
            expression = getattr(first, 'expression', None)
            ordered = getattr(expression, 'name', None) == field and not getattr(first, 'descending', False)
        opts = self.model._meta
        return {
            'url': self._baton_reorder_url(opts.app_label, cast(str, opts.model_name)),
            'can_change': self.has_change_permission(request),  # type: ignore[attr-defined]
            'ordered': ordered,
            'reset_url': cl.get_query_string(remove=[ORDER_VAR]),
        }

    def _baton_reorder_url(self, app_label: str, model_name: str) -> str:
        from django.urls import reverse
        return reverse(
            '%s:%s_%s_baton_reorder' % (self.admin_site.name, app_label, model_name),  # type: ignore[attr-defined]
        )


def _theme_field(name: str, **attrs: str) -> dict[str, str]:
    # the theme-field controller previews the value on the page while editing
    return {'data-baton-controller': 'theme-field', 'data-baton-theme-field': name, **attrs}


class BatonThemeForm(forms.ModelForm):
    class Meta:
        model = BatonTheme
        fields = '__all__'
        widgets = {
            'primary': forms.TextInput(attrs=_theme_field('primary', placeholder='#1f883d', autocomplete='off', spellcheck='false')),
            'accent': forms.TextInput(attrs=_theme_field('accent', placeholder='#0969da', autocomplete='off', spellcheck='false')),
            'primary_dark': forms.TextInput(attrs=_theme_field('primary_dark', placeholder='#347d39', autocomplete='off', spellcheck='false')),
            'accent_dark': forms.TextInput(attrs=_theme_field('accent_dark', placeholder='#316dca', autocomplete='off', spellcheck='false')),
            'sidebar': forms.TextInput(attrs=_theme_field('sidebar', placeholder='#ffffff', autocomplete='off', spellcheck='false')),
            'sidebar_dark': forms.TextInput(attrs=_theme_field('sidebar_dark', placeholder='#212830', autocomplete='off', spellcheck='false')),
            'surface': forms.TextInput(attrs=_theme_field('surface', placeholder='#ffffff', autocomplete='off', spellcheck='false')),
            'surface_dark': forms.TextInput(attrs=_theme_field('surface_dark', placeholder='#212830', autocomplete='off', spellcheck='false')),
            'radius': forms.Select(attrs=_theme_field('radius')),
            'density': forms.Select(attrs=_theme_field('density')),
            'font': forms.TextInput(attrs=_theme_field('font', placeholder='Inter, sans-serif', spellcheck='false')),
            'font_size': forms.Select(attrs=_theme_field('font_size')),
            'css': forms.Textarea(attrs={**_theme_field('css'), 'rows': 12, 'spellcheck': 'false', 'class': 'vLargeTextField font-mono'}),
        }

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        # an empty field keeps the value of BATON['THEME']: the placeholder shows
        # it in place of the one of Baton, the preview of the page uses it
        for name, value in clean_theme(settings_theme()).items():
            field = self.fields.get(name)
            if name == 'css' or not value or field is None:
                continue
            field.widget.attrs['data-baton-theme-default'] = value
            if isinstance(field.widget, forms.TextInput):
                field.widget.attrs['placeholder'] = value


@admin.register(BatonTheme)
class BatonThemeAdmin(admin.ModelAdmin):
    form = BatonThemeForm
    list_display = ('name', 'active')
    list_editable = ('active',)
    fieldsets = (
        (None, {'fields': ('name', 'active')}),
        (gettext_lazy('Look'), {
            'fields': (
                ('primary', 'accent'), ('primary_dark', 'accent_dark'), ('sidebar', 'sidebar_dark'), ('surface', 'surface_dark'),
                ('radius', 'density'), ('font', 'font_size'),
            ),
            'description': gettext_lazy('The page shows the values while you change them. The empty ones keep the ones of the settings (BATON["THEME"]) or of Baton.'),
        }),
        (gettext_lazy('Extra CSS'), {'fields': ('css',)}),
    )


def _titled(base: type[FieldListFilter], title: str | Promise) -> type[FieldListFilter]:
    """A filter of a field with a title of its own, not the field's name."""

    class Titled(base):  # type: ignore[valid-type, misc]
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            self.title = title

    return Titled


class HistoryAppFilter(admin.SimpleListFilter):
    """The app of the objects of the actions (the models of an app at once)."""

    title = gettext_lazy('App')
    parameter_name = 'app'

    def lookups(self, request: HttpRequest, model_admin: admin.ModelAdmin[Any]) -> list[tuple[str, str]]:
        labels = (
            LogEntry.objects.exclude(content_type=None)
            .values_list('content_type__app_label', flat=True).distinct()
        )
        choices = []
        for label in set(labels):
            try:
                choices.append((label, str(django_apps.get_app_config(label).verbose_name)))
            except LookupError:
                choices.append((label, label))
        return sorted(choices, key=lambda choice: choice[1].lower())

    def queryset(self, request: HttpRequest, queryset: QuerySet[Any]) -> QuerySet[Any]:
        return queryset.filter(content_type__app_label=self.value()) if self.value() else queryset


class HistoryModelFilter(RelatedOnlyFieldListFilter):
    """The model of the objects of the actions, by its name and its app."""

    include_empty_choice = False  # type: ignore[assignment]

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.title = gettext_lazy('Model')

    def field_choices(self, field: Any, request: HttpRequest, model_admin: admin.ModelAdmin[Any]) -> list[tuple[str, StrOrPromise]]:
        from django.contrib.contenttypes.models import ContentType

        ids = model_admin.get_queryset(request).values_list('content_type', flat=True).distinct()
        choices: list[tuple[str, StrOrPromise]] = []
        for content_type in ContentType.objects.filter(pk__in=ids):
            try:
                app = django_apps.get_app_config(content_type.app_label).verbose_name
            except LookupError:
                app = content_type.app_label
            choices.append((str(content_type.pk), f'{capfirst(content_type.name)} ({app})'))
        return sorted(choices, key=lambda choice: str(choice[1]).lower())


class BatonLogEntryAdmin(admin.ModelAdmin):
    """The history of the admin: every action of every user (Django's
    LogEntry), for the superusers only, read only. Baton registers it for its
    proxy History (BATON['HISTORY'])."""

    list_display = ('action_time', 'user', 'action', 'model_label', 'object_link', 'details')
    list_display_links = ('action_time',)
    list_filter = (
        ('action_flag', _titled(ChoicesFieldListFilter, gettext_lazy('Action'))),
        ('user', _titled(RelatedOnlyFieldListFilter, gettext_lazy('User'))),
        HistoryAppFilter,
        ('content_type', HistoryModelFilter),
        ('action_time', _titled(DateFieldListFilter, gettext_lazy('Date/time'))),
    )
    date_hierarchy = 'action_time'
    list_select_related = ('user', 'content_type')
    list_per_page = 50
    # "100 actions", where the name of the page is "history"
    baton_count_names = (gettext_lazy('action'), gettext_lazy('actions'))
    fields = ('action_time', 'user', 'action', 'model_label', 'object_link', 'details')
    readonly_fields = ('action', 'model_label', 'object_link', 'details')

    def get_search_fields(self, request: HttpRequest) -> list[str]:
        return ['object_repr', 'change_message', f'user__{get_user_model().USERNAME_FIELD}']

    def has_module_permission(self, request: HttpRequest) -> bool:
        return bool(request.user.is_active and request.user.is_superuser)

    def has_view_permission(self, request: HttpRequest, obj: Model | None = None) -> bool:
        return self.has_module_permission(request)

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: Model | None = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: Model | None = None) -> bool:
        return False

    @admin.display(description=gettext_lazy('Action'), ordering='action_flag')
    def action(self, entry: LogEntry) -> str:
        kind = 'add' if entry.is_addition() else 'delete' if entry.is_deletion() else 'change'
        return format_html('<span class="baton-log-action baton-log-{}">{}</span>', kind, entry.get_action_flag_display())

    @admin.display(description=gettext_lazy('Model'), ordering='content_type')
    def model_label(self, entry: LogEntry) -> str:
        return capfirst(entry.content_type.name) if entry.content_type else '-'

    @admin.display(description=gettext_lazy('Object'), ordering='object_repr')
    def object_link(self, entry: LogEntry) -> str:
        url = None if entry.is_deletion() else entry.get_admin_url()
        return format_html('<a href="{}">{}</a>', url, entry.object_repr) if url else entry.object_repr

    @admin.display(description=gettext_lazy('Details'))
    def details(self, entry: LogEntry) -> str:
        """Django's message, one line for each change, with no full stops."""
        try:
            changes = json.loads(entry.change_message) if entry.change_message.startswith('[') else None
        except json.JSONDecodeError:
            changes = None
        if not isinstance(changes, list) or not changes:
            return entry.get_change_message().rstrip('.') or '-'
        lines = [
            LogEntry(change_message=json.dumps([change])).get_change_message().rstrip('.')
            for change in changes
        ]
        return format_html_join('', '<span class="block">{}</span>', ((line,) for line in lines if line))
