"""Template tags of Baton's change form: tabs, field includes, labels."""
from __future__ import annotations

import re
from typing import Any, TypedDict

from django import template
from django.utils.html import format_html
from django.utils.safestring import SafeString
from django.utils.text import capfirst

from ..config import get_config

register = template.Library()


class TabItem(TypedDict, total=False):
    kind: str  # fieldset | inline
    fieldset: Any
    index: int
    formset: Any


class Tab(TypedDict):
    id: str
    label: str
    items: list[TabItem]
    errors: int
    # a Lucide icon next to the label, optional
    icon: str | None


class FormLayout(TypedDict):
    tabs: list[Tab]
    # fieldsets out of the tabs (tab-fs-none), above them
    top: list[TabItem]
    # the prefixes of the inlines rendered inside the tabs
    tabbed_inlines: list[str]


def _classes(fieldset: Any) -> list[str]:
    return str(getattr(fieldset, "classes", "") or "").split()


def _field_names(fieldset: Any) -> list[str]:
    names: list[str] = []
    for line in getattr(fieldset, "fields", ()) or ():
        if isinstance(line, (list, tuple)):
            names.extend(str(name) for name in line)
        else:
            names.append(str(line))
    return names


def _fieldset_errors(fieldset: Any) -> int:
    errors = getattr(fieldset.form, "errors", {}) or {}
    return sum(len(errors.get(name, [])) for name in _field_names(fieldset))


def _inline_errors(formset: Any) -> int:
    try:
        return int(formset.formset.total_error_count())
    except Exception:  # noqa: BLE001 - a formset that is not bound
        return 0


def _find_inline(inlines: list[Any], name: str) -> Any | None:
    """The inline whose prefix is `name` (or `name_set`, without related_name)."""
    for formset in inlines:
        prefix = getattr(formset.formset, "prefix", "")
        if prefix in (name, f"{name}_set"):
            return formset
    return None


def _inline_label(formset: Any) -> str:
    return str(capfirst(formset.opts.verbose_name_plural))


@register.simple_tag
def baton_form_layout(adminform: Any, inline_admin_formsets: Any) -> FormLayout:
    """The tabs of the form, from the classes of its baton-tabs-init fieldset.

    baton-tab-fs-NAME is the fieldset with the tab-fs-NAME class,
    baton-tab-inline-PREFIX an inline, baton-tab-group-A--B several of them in
    one tab; order-N places the main tab (the init fieldset, with every
    fieldset that belongs to no tab) at the position N. Without an init
    fieldset there are no tabs.
    """
    fieldsets = list(adminform)
    inlines = list(inline_admin_formsets or [])
    empty: FormLayout = {"tabs": [], "top": [], "tabbed_inlines": []}

    init = [i for i, fs in enumerate(fieldsets) if "baton-tabs-init" in _classes(fs)]
    if len(init) != 1:
        return empty
    init_index = init[0]
    init_classes = _classes(fieldsets[init_index])

    specs: list[str] = []
    main_order = 0
    for cls in init_classes:
        if cls.startswith("baton-tab-"):
            specs.append(cls[len("baton-tab-"):])
        match = re.fullmatch(r"order-(\d+)", cls)
        if match:
            main_order = int(match.group(1))

    def fieldset_item(name: str) -> TabItem | None:
        for index, fs in enumerate(fieldsets):
            if f"tab-{name}" in _classes(fs):
                return {"kind": "fieldset", "fieldset": fs, "index": index}
        return None

    def inline_item(name: str) -> TabItem | None:
        formset = _find_inline(inlines, name[len("inline-"):])
        return {"kind": "inline", "formset": formset} if formset else None

    def item_for(name: str) -> TabItem | None:
        return inline_item(name) if name.startswith("inline-") else fieldset_item(name)

    def label_for(item: TabItem) -> str:
        if item["kind"] == "inline":
            return _inline_label(item["formset"])
        return str(item["fieldset"].name or "")

    icons = getattr(getattr(adminform, "model_admin", None), "baton_tab_icons", None) or {}

    def icon_for(tab_id: str, items: list[TabItem]) -> str | None:
        """baton_tab_icons of the ModelAdmin, or a tab-icon-NAME class of a fieldset of the tab."""
        if icons.get(tab_id):
            return str(icons[tab_id])
        for item in items:
            if item["kind"] != "fieldset":
                continue
            for cls in _classes(item["fieldset"]):
                if cls.startswith("tab-icon-"):
                    return cls[len("tab-icon-"):]
        return None

    def errors_for(items: list[TabItem]) -> int:
        return sum(_inline_errors(i["formset"]) if i["kind"] == "inline" else _fieldset_errors(i["fieldset"]) for i in items)

    tabs: list[Tab] = []
    used_fieldsets: set[int] = {init_index}
    tabbed_inlines: list[str] = []
    for spec in specs:
        names = spec[len("group-"):].split("--") if spec.startswith("group-") else [spec]
        items = [item for item in (item_for(name) for name in names) if item]
        if not items:
            continue
        for item in items:
            if item["kind"] == "fieldset":
                used_fieldsets.add(item["index"])
            else:
                tabbed_inlines.append(item["formset"].formset.prefix)
        tabs.append({"id": spec, "label": label_for(items[0]), "items": items, "errors": errors_for(items), "icon": icon_for(spec, items)})

    top: list[TabItem] = []
    main_items: list[TabItem] = []
    for index, fs in enumerate(fieldsets):
        if index in used_fieldsets and index != init_index:
            continue
        entry: TabItem = {"kind": "fieldset", "fieldset": fs, "index": index}
        if "tab-fs-none" in _classes(fs):
            top.append(entry)
        else:
            main_items.append(entry)
    main: Tab = {
        "id": "main-tab",
        "label": str(fieldsets[init_index].name or ""),
        "items": main_items,
        "errors": errors_for(main_items),
        # the init fieldset first: its tab-icon-NAME is the one of the main tab
        "icon": icon_for("main-tab", [{"kind": "fieldset", "fieldset": fieldsets[init_index], "index": init_index}, *main_items]),
    }
    tabs.insert(min(main_order, len(tabs)), main)
    return {"tabs": tabs, "top": top, "tabbed_inlines": tabbed_inlines}


class ErrorLink(TypedDict):
    # where the error is: the label of the field, after its inline row
    label: str
    message: str
    # the id of the field (or of the inline row) the link leads to
    target: str


def _form_error_links(form: Any, prefix_label: str = "") -> list[ErrorLink]:
    links: list[ErrorLink] = []
    for name, errors in (getattr(form, "errors", None) or {}).items():
        if name == "__all__" or name not in form.fields or not errors:
            continue
        bound = form[name]
        label = str(capfirst(bound.label or name))
        target = bound.id_for_label or bound.auto_id or ""
        links.append({"label": f"{prefix_label}{label}", "message": str(errors[0]), "target": target})
    return links


@register.simple_tag
def baton_error_links(adminform: Any, inline_admin_formsets: Any) -> list[ErrorLink]:
    """The fields with an error, in the order of the form, then of its inlines,
    for the summary above the form (the errors of the whole form are Django's)."""
    form = getattr(adminform, "form", None)
    links = _form_error_links(form) if form is not None else []
    for inline in inline_admin_formsets or []:
        formset = inline.formset
        name = str(capfirst(inline.opts.verbose_name))
        for index, inline_form in enumerate(getattr(formset, "forms", [])):
            if not getattr(inline_form, "errors", None):
                continue
            row = f"{formset.prefix}-{index}"
            links.extend(_form_error_links(inline_form, f"{name} {index + 1} · "))
            for message in inline_form.non_field_errors():
                links.append({"label": f"{name} {index + 1}", "message": str(message), "target": row})
        for message in formset.non_form_errors():
            links.append({"label": _inline_label(inline), "message": str(message), "target": f"{formset.prefix}-group"})
    return links


@register.simple_tag
def baton_form_includes(model_admin: Any) -> dict[str, dict[str, list[str]]]:
    """baton_form_includes of the ModelAdmin, by field and position."""
    includes: dict[str, dict[str, list[str]]] = {}
    for template_name, field, position in getattr(model_admin, "baton_form_includes", None) or ():
        includes.setdefault(str(field), {}).setdefault(str(position), []).append(template_name)
    return includes


@register.simple_tag
def baton_fieldset_includes(fieldset: Any, position: str) -> list[str]:
    """The templates of baton_fieldset_includes of the ModelAdmin for this
    fieldset, chosen by one of its classes (tab-fs-NAME, or one of the
    project), at a position: top (before its fields), bottom (after them)."""
    classes = set(_classes(fieldset))
    model_admin = getattr(fieldset, "model_admin", None)
    return [
        str(template_name)
        for template_name, css_class, where in getattr(model_admin, "baton_fieldset_includes", None) or ()
        if where == position and css_class in classes
    ]


@register.simple_tag
def baton_line_includes(includes: Any, line: Any, position: str) -> list[str]:
    """The includes of the fields of a fieldset line, at a position."""
    if not includes:
        return []
    found: list[str] = []
    for field in line:
        name = getattr(field.field, "name", None) if not isinstance(field.field, dict) else field.field.get("name")
        found.extend(includes.get(str(name), {}).get(position, []))
    return found


@register.filter
def baton_label(field: Any) -> SafeString:
    """The label of an admin field, without Django's trailing colon."""
    if getattr(field, "is_readonly", False):
        data = field.field
        return format_html('<label class="b-field-label">{}</label>', capfirst(data.get("label", "")))
    bound = field.field
    classes = ["b-field-label"]
    if bound.field.required:
        classes.append("required")
    if getattr(field, "is_checkbox", False):
        classes.append("vCheckboxLabel")
    return bound.label_tag(attrs={"class": " ".join(classes)}, label_suffix="")


class FieldsetRow(TypedDict):
    lines: list[Any]
    # the lines are the versions of one field in several languages
    translated: bool


def _translation_of(line: Any) -> tuple[str, str] | None:
    """(original field, language) when the line is one translated field."""
    try:
        from modeltranslation.fields import TranslationField
    except Exception:  # noqa: BLE001 - not installed, or not configured
        return None
    fields = list(getattr(line, "fields", []) or [])
    if len(fields) != 1:
        return None
    model = getattr(getattr(line.form, "_meta", None), "model", None)
    if model is None:
        return None
    try:
        field = model._meta.get_field(fields[0])
    except Exception:  # noqa: BLE001 - a readonly or form-only field
        return None
    if not isinstance(field, TranslationField):
        return None
    return field.translated_field.name, field.language


@register.simple_tag
def baton_fieldset_rows(fieldset: Any) -> list[FieldsetRow]:
    """The lines of a fieldset, the translations of a field (modeltranslation)
    grouped in one row, unless BATON['GROUP_TRANSLATED_FIELDS'] is False."""
    lines = list(fieldset)
    if not get_config("GROUP_TRANSLATED_FIELDS"):
        return [{"lines": [line], "translated": False} for line in lines]
    rows: list[FieldsetRow] = []
    current: str | None = None
    for line in lines:
        info = _translation_of(line)
        original = info[0] if info else None
        if original and original == current and rows:
            rows[-1]["lines"].append(line)
            rows[-1]["translated"] = True
        else:
            rows.append({"lines": [line], "translated": False})
        current = original
    return rows
