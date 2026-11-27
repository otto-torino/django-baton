"""Template tags of Baton's changelist."""
from __future__ import annotations

from typing import Any, TypedDict
from urllib.parse import urlencode

from django import template
from django.contrib.admin.views.main import ALL_VAR, PAGE_VAR, SEARCH_VAR

register = template.Library()


class ActiveFilter(TypedDict):
    title: str
    value: str
    remove_url: str


class PageSize(TypedDict):
    size: int
    url: str
    selected: bool


def _query(cl: Any, remove: tuple[str, ...] = (), new: dict[str, Any] | None = None) -> str:
    """The changelist query string without the exact `remove` keys, plus `new`.

    ChangeList.get_query_string removes keys by prefix ("q" would drop
    "quality__exact" too), hence this exact-match variant.
    """
    params = {k: v for k, v in cl.params.items() if k not in remove}
    params.update(new or {})
    return "?" + urlencode(sorted(params.items()), doseq=True)


@register.simple_tag
def baton_active_filters(cl: Any) -> list[ActiveFilter]:
    """The list filters in use, with what they filter on and how to remove them."""
    active: list[ActiveFilter] = []
    for spec in getattr(cl, "filter_specs", []):
        expected = spec.expected_parameters() or []
        used = [name for name in expected if name in cl.params]
        if not used:
            continue
        values = [
            str(choice.get("display"))
            for choice in spec.choices(cl)
            if choice.get("selected") and not choice.get("reset") and choice.get("display") is not None
        ]
        if not values:
            # filters without labelled choices (text input, date range…)
            values = [str(cl.params[name]) for name in used if cl.params[name] not in ("", None)]
        active.append(
            {
                "title": str(spec.title),
                "value": ", ".join(values),
                "remove_url": _query(cl, remove=tuple(used) + (PAGE_VAR,)),
            }
        )
    return active


@register.simple_tag
def baton_clear_search_url(cl: Any) -> str:
    return _query(cl, remove=(SEARCH_VAR, PAGE_VAR))


@register.simple_tag
def baton_clear_filters_url(cl: Any) -> str:
    """The changelist without filters, keeping the search and the ordering."""
    keep = {k: v for k, v in cl.params.items() if k in (SEARCH_VAR, "o", "ps", ALL_VAR, "_popup", "_to_field")}
    return "?" + urlencode(sorted(keep.items()), doseq=True)


@register.simple_tag
def baton_page_sizes(cl: Any) -> list[PageSize]:
    """The page sizes of list_per_page_choices (BatonListPerPageMixin)."""
    choices = getattr(cl.model_admin, "list_per_page_choices", None) or []
    return [
        {
            "size": size,
            "url": _query(cl, remove=(PAGE_VAR, ALL_VAR), new={"ps": size}),
            "selected": size == cl.list_per_page and not cl.show_all,
        }
        for size in choices
    ]
