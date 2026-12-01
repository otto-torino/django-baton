"""The objects a deletion takes with it, on the confirmation pages.

Django's own list links only the objects with a page of their own in the
admin; the others are a name: an object edited inline, or the row of a
many-to-many relation, whose name is "Publication_editors object (6)". Here
an object with no page links the object it belongs to (where it is edited),
and the row of a many-to-many relation shows the two objects it joins.
"""
from __future__ import annotations

from typing import Any

from django.contrib.admin import AdminSite
from django.contrib.admin.options import EMPTY_VALUE_STRING
from django.contrib.admin.utils import NestedObjects, display_for_value, quote
from django.contrib.contenttypes.fields import GenericForeignKey
from django.db import router
from django.db.models import ForeignKey, Model
from django.http import HttpRequest
from django.urls import NoReverseMatch, reverse
from django.utils.html import format_html, format_html_join
from django.utils.safestring import SafeString
from django.utils.text import capfirst
from django.utils.translation import gettext


def _admin_link(obj: Model | None, request: HttpRequest, admin_site: AdminSite) -> SafeString | None:
    """The name of the object, as a link to its page when the user may see it."""
    if obj is None:
        return None
    model = type(obj)
    if not admin_site.is_registered(model):
        return None
    if not admin_site.get_model_admin(model).has_view_or_change_permission(request, obj):
        return None
    try:
        url = reverse(f"{admin_site.name}:{obj._meta.app_label}_{obj._meta.model_name}_change", args=(quote(obj.pk),))
    except NoReverseMatch:
        return None
    return format_html('<a href="{}">{}</a>', url, display_for_value(str(obj), EMPTY_VALUE_STRING))


def _parents(obj: Model) -> list[Model]:
    """The objects this one points to: its foreign keys, its generic one."""
    parents = []
    for field in obj._meta.get_fields():
        if isinstance(field, ForeignKey) or isinstance(field, GenericForeignKey):
            try:
                parent = getattr(obj, field.name)
            except Exception:  # a missing object, a broken generic relation
                continue
            if isinstance(parent, Model):
                parents.append(parent)
    return parents


def _edited_in(obj: Model, parent: Model, request: HttpRequest, admin_site: AdminSite) -> bool:
    """Whether the page of the parent edits the object, in an inline."""
    if not admin_site.is_registered(type(parent)):
        return False
    model_admin = admin_site.get_model_admin(type(parent))
    return any(inline.model is type(obj) for inline in model_admin.get_inlines(request, parent))


def format_deleted(
    obj: Model,
    request: HttpRequest,
    admin_site: AdminSite,
    perms_needed: set[str],
    listed_under: Model | None = None,
    deleting: frozenset[Model] = frozenset(),
) -> str:
    """The object, as an item of the list: listed_under is the object it is
    listed under, the one taking it with it; deleting, the objects deleted."""
    opts = obj._meta
    label = capfirst(opts.verbose_name)
    if admin_site.is_registered(type(obj)):
        if not admin_site.get_model_admin(type(obj)).has_delete_permission(request, obj):
            perms_needed.add(str(opts.verbose_name))
        link = _admin_link(obj, request, admin_site)
        return format_html("{}: {}", label, link) if link else f"{label}: {obj}"

    parents = _parents(obj)
    if opts.auto_created and len(parents) == 2:
        # the row of a many-to-many relation: the object it joins to the one
        # it is listed under (both, when listed under neither)
        # (Django names these rows in English: "News-tag relationship")
        others = [parent for parent in parents if parent != listed_under] or parents
        names = [_admin_link(parent, request, admin_site) or str(parent) for parent in others]
        if len(others) == 1:
            label = gettext("Link to %(model)s") % {"model": others[0]._meta.verbose_name}
        else:
            label = gettext("Link")
        return format_html("{}: {}", label, format_html_join(" – ", "{}", ((name,) for name in names)))

    # edited inline in the page of another object than the one it is listed
    # under: a link to that page
    for parent in parents:
        if parent == listed_under or parent in deleting or not _edited_in(obj, parent, request, admin_site):
            continue
        link = _admin_link(parent, request, admin_site)
        if link:
            return format_html('{}: {} <span class="baton-deleted-in">({})</span>', label, str(obj), link)
    return f"{label}: {obj}"


def _count_name(model: type[Model]) -> Any:
    """The name of the objects of a model in the summary; for the rows of a
    many-to-many relation, the two models they join."""
    if model._meta.auto_created:
        ends = [field.related_model for field in model._meta.fields if isinstance(field, ForeignKey)]
        if len(ends) == 2:
            return gettext("links between %(from)s and %(to)s") % {
                "from": ends[0]._meta.verbose_name_plural, "to": ends[1]._meta.verbose_name_plural,
            }
    return model._meta.verbose_name_plural


def get_deleted_objects(
    objs: Any, request: HttpRequest, admin_site: AdminSite
) -> tuple[list[Any], dict[Any, int], set[str], list[Any]]:
    """Django's get_deleted_objects (django.contrib.admin.utils), with the
    objects formatted by format_deleted."""
    try:
        obj = objs[0]
    except IndexError:
        return [], {}, set(), []
    using = router.db_for_write(obj._meta.model)
    collector = NestedObjects(using=using, origin=objs)
    collector.collect(objs)
    perms_needed: set[str] = set()
    # the object each one is listed under (NestedObjects: parent -> children)
    edges: dict[Any, Any] = collector.edges
    listed_under = {child: parent for parent, children in edges.items() for child in children}
    deleting = frozenset(objs)

    def format_callback(item: Model) -> str:
        return format_deleted(item, request, admin_site, perms_needed, listed_under.get(item), deleting)

    to_delete = collector.nested(format_callback)
    protected = [format_callback(item) for item in collector.protected]
    model_objs: dict[Any, Any] = collector.model_objs
    model_count = {_count_name(model): len(items) for model, items in model_objs.items()}
    return to_delete, model_count, perms_needed, protected
