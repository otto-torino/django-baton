"""Template tags of Baton's changelist."""
from __future__ import annotations

from typing import Any, TypedDict
from urllib.parse import urlencode

import re

from django import template
from django.utils.safestring import SafeString, mark_safe
from django.utils.translation import gettext as _

from ..icons import render_icon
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


# the yes / no / unknown images of Django (admin_list._boolean_icon,
# display_for_field) in a list or a readonly field
BOOLEAN_IMAGE = re.compile(r'<img src="[^"]*/admin/img/icon-(yes|no|unknown)\.svg" alt="[^"]*">')
BOOLEAN_ICONS = {"yes": "circle-check", "no": "circle-x", "unknown": "circle-help"}


@register.filter
def baton_booleans(html: Any) -> SafeString:
    """Django's images of the boolean values as Lucide icons, with a label for
    the screen readers: a check (success), a cross (muted), a question mark."""
    labels = {"yes": _("Yes"), "no": _("No"), "unknown": _("Unknown")}
    return mark_safe(BOOLEAN_IMAGE.sub(
        lambda match: str(render_icon(BOOLEAN_ICONS[match[1]], f"baton-boolean baton-boolean-{match[1]}", label=labels[match[1]])),
        str(html),
    ))
