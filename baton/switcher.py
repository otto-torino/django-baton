"""The objects of a model, to switch between them from the breadcrumbs of a
change form (baton/object_switcher.html): as the admin of the model sees them,
its queryset, permissions, search and ordering."""
from __future__ import annotations

from typing import Any

from django.contrib import admin
from django.contrib.admin.utils import quote
from django.db.models import Model
from django.http import HttpRequest
from django.urls import NoReverseMatch, reverse

# the objects shown at first, and for each search
LIMIT = 20


def model_admin_of(model: type[Model]) -> Any:
    return admin.site._registry.get(model)  # type: ignore[attr-defined]


def object_choices(request: HttpRequest, model: type[Model], query: str = "") -> list[dict[str, str]] | None:
    """Up to LIMIT objects of the model ({pk, label, url}), the ones matching the
    query if given; None when the user may not see them."""
    model_admin = model_admin_of(model)
    if model_admin is None or not model_admin.has_view_or_change_permission(request):
        return None
    queryset = model_admin.get_queryset(request)
    if query:
        if not model_admin.get_search_fields(request):
            return []
        queryset, may_have_duplicates = model_admin.get_search_results(request, queryset, query)
        if may_have_duplicates:
            queryset = queryset.distinct()
    if not queryset.ordered:
        queryset = queryset.order_by("-pk")
    opts = model._meta
    choices = []
    for obj in queryset[:LIMIT]:
        try:
            url = reverse(f"{model_admin.admin_site.name}:{opts.app_label}_{opts.model_name}_change", args=[quote(obj.pk)])
        except NoReverseMatch:
            continue
        choices.append({"pk": str(obj.pk), "label": str(obj), "url": url})
    return choices
