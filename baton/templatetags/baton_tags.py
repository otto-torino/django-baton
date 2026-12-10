from __future__ import annotations

import json
from typing import Any, cast

import requests
from datetime import date, timedelta
from decimal import Decimal
from django.urls import reverse
from urllib.parse import urlencode
from django.contrib.admin.utils import quote
from django.urls import NoReverseMatch
from django import template
from django.template import Context
from django.utils.safestring import SafeString, mark_safe
from django.utils.text import capfirst
from django.utils.translation import get_language, gettext as _, gettext_lazy
from django.conf import settings
from django.core.exceptions import FieldDoesNotExist
from django.utils.module_loading import import_string


from ..config import DEFAULT_CORRECTION_SELECTORS, get_config
from ..dashboard import (
    DashboardTab,
    ai_credentials_configured,
    dashboard_tabs,
    quick_add,
)
from ..ai import AIModels
from ..ai_catalog import configured_models, model_status
from ..i18n import js_catalog
from ..icons import render_icon
from ..menu import _path_without_language, app_list, model_icon, page_icon, sidebar_menu, url_icons
from ..palette import palette_data
from ..switcher import model_admin_of, object_choices
from ..theme import get_theme, theme_css, theme_extra_css, theme_variables_css

register = template.Library()

def get_ai_models(ai_config: dict[str, Any]) -> dict[str, Any]:
    return configured_models(ai_config)


@register.simple_tag
def baton_icon(name: str | None, css_class: str = "", label: str | None = None) -> str:
    """{% baton_icon "house" "size-5" %}: an inline Lucide icon (see baton/icons.py)."""
    return render_icon(name, css_class, label)


@register.inclusion_tag("baton/menu.html", takes_context=True)
def baton_menu(context: Context) -> dict[str, Any]:
    """The sidebar menu, with the voice of the current page active."""
    request = context.get("request")
    if request is None or not getattr(request, "user", None) or not request.user.is_active:
        return {"sections": [], "always_open": False}
    return {"sections": sidebar_menu(request), "always_open": bool(get_config("MENU_SECTIONS_ALWAYS_OPEN"))}


@register.simple_tag(takes_context=True)
def baton_page_icon(context: Context) -> str:
    """The icon of the menu voice of the current page, rendered, or nothing."""
    request = context.get("request")
    if request is None or not getattr(request, "user", None) or not request.user.is_active:
        return ""
    name = page_icon(request)
    return render_icon(name, "size-5") if name else ""


@register.simple_tag(takes_context=True)
def baton_model_icon(context: Context, url: str | None, css_class: str = "") -> str:
    """The icon of the menu voice of a url (a changelist), or a table."""
    request = context.get("request")
    name = None
    if request is not None and url and getattr(request, "user", None) and request.user.is_active:
        name = url_icons(request).get(_path_without_language(str(url)))
    return render_icon(name or "table-2", css_class)


@register.inclusion_tag('baton/model_switcher.html', takes_context=True)
def baton_model_switcher(context: Context) -> dict[str, Any]:
    """The models of the app of the current page, to switch between them (at least two)."""
    request = context.get("request")
    opts = context.get("opts")
    if request is None or opts is None or not getattr(request, "user", None) or not request.user.is_active:
        return {}
    app = next((app for app in app_list(request) if app.get("app_label") == getattr(opts, "app_label", None)), None)
    if app is None:
        return {}
    models = [
        {
            "label": model.get("name", ""),
            "url": model["admin_url"],
            "current": str(model.get("object_name", "")).lower() == getattr(opts, "model_name", None),
        }
        for model in app.get("models", [])
        if model.get("admin_url")
    ]
    current = next((model for model in models if model["current"]), None)
    if current is None or len(models) < 2:
        return {}
    # the request: baton_model_icon finds the icons of the menu with it
    return {
        "models": models,
        "current": current,
        "app": app.get("name", ""),
        "request": request,
        # for the inline script that places its button
        "csp_nonce": context.get("csp_nonce"),
    }


@register.inclusion_tag('baton/object_switcher.html', takes_context=True)
def baton_object_switcher(context: Context) -> dict[str, Any]:
    """The objects of the model of a change form, to switch between them (at least two)."""
    request = context.get("request")
    opts = context.get("opts")
    original = context.get("original")
    if request is None or opts is None or original is None or context.get("add") or context.get("is_popup"):
        return {}
    if not getattr(request, "user", None) or not request.user.is_active or not isinstance(original, opts.model):
        return {}
    items = object_choices(request, opts.model)
    if not items or len(items) < 2:
        return {}
    model_admin = model_admin_of(opts.model)
    try:
        current_url = reverse(
            f"{model_admin.admin_site.name}:{opts.app_label}_{opts.model_name}_change", args=[quote(original.pk)]
        )
    except NoReverseMatch:
        return {}
    # the current object is shown, also when it is not among the first ones
    if not any(item["url"] == current_url for item in items):
        items.insert(0, {"pk": str(original.pk), "label": str(original), "url": current_url})
    search_url = ""
    if model_admin.get_search_fields(request):
        # the language of the page: the names of the objects in it (modeltranslation…)
        params = {'app': opts.app_label, 'model': opts.model_name, 'lang': get_language() or ''}
        search_url = f"{reverse('baton-object-switch')}?{urlencode(params)}"
    return {
        "items": items,
        "current_url": current_url,
        "title": capfirst(opts.verbose_name_plural),
        "name": opts.verbose_name_plural,
        "search_url": search_url,
        "csp_nonce": context.get("csp_nonce"),
    }


@register.simple_tag(takes_context=True)
def baton_page_meta(context: Context, label: Any, detail: Any = "") -> dict[str, str]:
    """What the sidebar remembers of the page (pinned, recent): json_script#baton-page."""
    request = context.get("request")
    if request is None or not getattr(request, "user", None) or not request.user.is_active:
        return {}
    # the icon of its voice in the menu, else (an object, a model out of the menu) the one of its model
    opts = context.get("opts")
    name = page_icon(request) or (model_icon(request, opts) if opts is not None else None)
    return {
        "url": request.path,
        # the page in every language: the path without the language prefix
        "key": _path_without_language(request.path),
        "label": str(label),
        "detail": str(detail or ""),
        "icon": render_icon(name) if name else render_icon("file"),
    }


@register.simple_tag(takes_context=True)
def baton_palette_data(context: Context) -> dict[str, Any]:
    """What the command palette offers, for json_script#baton-palette-data."""
    request = context.get("request")
    if request is None or not getattr(request, "user", None) or not request.user.is_active:
        return {"items": [], "search": None, "links": {}}
    data = palette_data(request)
    links = {**data["links"], "site": str(context.get("site_url") or "")}
    # the language prefix of this page ("/it", or "") and the languages: the
    # pinned and recent pages are stored without it, and shown with the current one
    key = _path_without_language(request.path)
    return {
        "items": data["items"],
        "search": data["search"],
        "links": links,
        "prefix": request.path[: len(request.path) - len(key)],
        "languages": [code for code, _name in settings.LANGUAGES] if settings.USE_I18N else [],
    }


@register.simple_tag
def baton_i18n() -> dict[str, str]:
    """The translated strings of the JS, for json_script#baton-i18n."""
    return js_catalog()


@register.simple_tag
def baton_search_fields(cl: Any) -> list[str]:
    """Readable labels for the effective (possibly request-specific) search fields."""
    labels = []
    for search_field in cl.search_fields:
        path = search_field.removeprefix("^").removeprefix("=").removeprefix("@")
        model = cl.model
        parts = []
        for name in path.split("__"):
            try:
                field = model._meta.pk if name == "pk" else model._meta.get_field(name)
            except FieldDoesNotExist:
                # A lookup/transform suffix is not part of the field's label.
                break
            parts.append(str(capfirst(getattr(field, "verbose_name", field.name))))
            if not field.is_relation:
                break
            model = field.related_model
        label = " → ".join(parts) if parts else str(capfirst(path.replace("__", " → ").replace("_", " ")))
        if label not in labels:
            labels.append(label)
    return labels


@register.simple_tag
def baton_config() -> dict[str, Any]:
    # retrieve the default language
    default_language = None
    try:
        default_language = getattr(settings, "MODELTRANSLATION_DEFAULT_LANGUAGE")
    except AttributeError:
        default_language = settings.LANGUAGES[0][0]
    except:
        pass

    # retrieve other languages for translations
    other_languages = []
    try:
        other_languages = [l[0] for l in settings.LANGUAGES if l[0] != default_language]
    except:
        pass

    ai_config = get_config('AI') or {}
    ai_models = get_ai_models(ai_config)

    conf = {
        "api": {
            "app_list": reverse('baton-app-list-json'),
        },
        "ai": {
            "translationsModel": ai_models.get('TRANSLATIONS_MODEL', AIModels.BATON_GPT_4O_MINI),
            "correctionsModel": ai_models.get('CORRECTIONS_MODEL', AIModels.BATON_GPT_4O_MINI),
            "summarizationsModel": ai_models.get('SUMMARIZATIONS_MODEL', AIModels.BATON_GPT_4O_MINI),
            "imagesModel": ai_models.get('IMAGES_MODEL', AIModels.BATON_GPT_IMAGE_1_5),
            "visionModel": ai_models.get('VISION_MODEL', AIModels.BATON_GPT_4O_MINI),
            "tagSuggestionsModel": ai_models.get('TAG_SUGGESTIONS_MODEL', AIModels.BATON_GPT_4O_MINI),
            "enableTranslations": ai_config.get('ENABLE_TRANSLATIONS', False) if (get_config('BATON_CLIENT_ID') and get_config('BATON_CLIENT_SECRET')) else False,
            "enableCorrections": ai_config.get('ENABLE_CORRECTIONS', False) if (get_config('BATON_CLIENT_ID') and get_config('BATON_CLIENT_SECRET')) else False,
            "enableImageGeneration": ai_config.get('ENABLE_IMAGE_GENERATION', True) if (get_config('BATON_CLIENT_ID') and get_config('BATON_CLIENT_SECRET')) else False,
            # the credentials are set: without them no AI button is shown
            "ready": bool(get_config('BATON_CLIENT_ID') and get_config('BATON_CLIENT_SECRET')),
            "correctionSelectors": ai_config.get('CORRECTION_SELECTORS', DEFAULT_CORRECTION_SELECTORS),
            "translateApiUrl": reverse('baton-translate'),
            "summarizeApiUrl": reverse('baton-summarize'),
            "visionApiUrl": reverse('baton-vision'),
            "generateImageApiUrl": reverse('baton-generate-image'),
            "correctApiUrl": reverse('baton-correct'),
            "suggestTagsApiUrl": reverse('baton-suggest-tags'),
            "createTagsApiUrl": reverse('baton-create-tags'),
        },
        "confirmUnsavedChanges": get_config('CONFIRM_UNSAVED_CHANGES'),
        "showMultipartUploading": get_config('SHOW_MULTIPART_UPLOADING'),
        "enableImagesPreview": get_config('ENABLE_IMAGES_PREVIEW'),
        "imagePreviewWidth": get_config('IMAGE_PREVIEW_WIDTH'),
        "selectSearchThreshold": get_config('SELECT_SEARCH_THRESHOLD'),
        "menuAlwaysCollapsed": get_config('MENU_ALWAYS_COLLAPSED'),
        "menuSectionsAlwaysOpen": bool(get_config('MENU_SECTIONS_ALWAYS_OPEN')),
        "messagesToasts": get_config('MESSAGES_TOASTS'),
        "loginSplash": get_config('LOGIN_SPLASH'),
        "searchField": get_config('SEARCH_FIELD'),
        "forceTheme": get_config('FORCE_THEME'),
        "defaultLanguage": default_language,
        "otherLanguages": other_languages,
    }

    if get_config('BATON_CLIENT_ID') and get_config('BATON_CLIENT_SECRET'):
        unavailable, warnings = model_status(ai_models)
    else:
        unavailable, warnings = [], []
    conf['ai']['unavailableFeatures'] = unavailable
    conf['ai']['warnings'] = warnings
    for feature, key in [('TRANSLATIONS', 'enableTranslations'), ('CORRECTIONS', 'enableCorrections'), ('IMAGES', 'enableImageGeneration')]:
        if feature in unavailable:
            conf['ai'][key] = False

    return conf


@register.simple_tag
def baton_config_value(key: str) -> Any:
    return get_config(key)


@register.inclusion_tag("baton/ai_warnings.html", takes_context=True)
def baton_ai_warnings(context: Context) -> dict[str, Any]:
    if not context.get("has_permission"):
        return {}
    return {"warnings": baton_config()["ai"]["warnings"]}


@register.simple_tag(takes_context=True)
def baton_quick_add(context: Context) -> list[dict[str, str]]:
    """"Add …" for the models the user added objects to lately (baton/dashboard.py)."""
    request = context.get("request")
    return quick_add(request) if request is not None else []


@register.simple_tag(takes_context=True)
def baton_dashboard_tabs(context: Context) -> list[DashboardTab]:
    """The tabs of the dashboard the user may see, from BATON['DASHBOARD_TABS']
    (baton/dashboard.py); none, the apps."""
    return dashboard_tabs(context.get("request"))


@register.simple_tag(takes_context=True)
def baton_dashboard_tab_content(context: Context, tab: DashboardTab) -> SafeString:
    """The template of a tab of the dashboard, with the context of the page and
    the variables of the tab ("context")."""
    template_name = tab["template"]
    if template_name is None:
        return mark_safe("")
    template_obj = context.template.engine.get_template(template_name) if context.template else None
    if template_obj is None:
        return mark_safe("")
    with context.push(**tab["context"]):
        return mark_safe(template_obj.render(context))


@register.simple_tag
def baton_ai_credentials_configured() -> bool:
    """Whether the Baton AI credentials are set.

    The opt-in AI features (summarize, vision, tag suggestions) are wired in the
    change form only when this is true, so their buttons do not show up when the
    AI cannot be reached, consistently with translations and corrections.
    """
    return ai_credentials_configured()


class ThemeValues(dict[str, Any]):
    """The values of {% baton_theme as … %}. Written out, nothing: Baton 4 and 5
    had the projects put {% baton_theme %} in their admin/base_site.html, which
    would otherwise print this dict at the top of every page."""

    def __str__(self) -> str:
        return ""


@register.simple_tag(takes_context=True)
def baton_theme(context: Context) -> ThemeValues:
    """The theme of the admin (BATON['THEME'] and the active BatonTheme): its
    values, for the attributes of <html>, and its <style> (see baton/theme.html).
    On the change form of a BatonTheme, the theme being edited, the whole page
    in it (the header, the sidebar…), active or not; its variables and its
    extra CSS then in two <style>, which the form previews while it changes."""
    from baton.models import BatonTheme

    opts = context.get("opts")
    editing = getattr(opts, "model", None) is BatonTheme and context.get("adminform") is not None
    theme = get_theme(context.get("original"), editing=editing)
    # the values are validated (baton/theme.py); the extra CSS cannot close the <style>
    return ThemeValues({
        **theme,
        'editing': editing,
        'style': mark_safe(theme_css(theme)),
        'style_variables': mark_safe(theme_variables_css(theme)),
        'style_extra': mark_safe(theme_extra_css(theme)),
    })

@register.inclusion_tag('baton/footer.html', takes_context=True)
def footer(context: Context) -> dict[str, Any]:
    user = context['user']
    return {
        'user': user,
        'support_href': get_config('SUPPORT_HREF'),
        'site_title': get_config('SITE_TITLE'),
        'copyright': get_config('COPYRIGHT'),
        'powered_by': get_config('POWERED_BY'),
        # forwarded so the language switcher form can render csrf + the next path
        'request': context.get('request'),
        'csrf_token': context.get('csrf_token'),
    }


@register.simple_tag(takes_context=True)
def call_model_admin_method(context: Context, **kwargs: Any) -> Any:
    try:
        model_admin = kwargs.pop('model_admin')
        method = kwargs.pop('method')
        return getattr(model_admin, method)(context['request'], **kwargs)
    except Exception as e:
        return None


@register.filter
def to_json(python_dict: Any) -> str:
    return json.dumps(python_dict)


STATS_FEATURES = (
    ("translations", gettext_lazy("Translations")),
    ("summarizations", gettext_lazy("Summaries")),
    ("corrections", gettext_lazy("Corrections")),
    ("vision", gettext_lazy("Image alt texts")),
    ("images", gettext_lazy("Image generation")),
)
STATS_DAYS = 15
# seconds the stats wait for the Baton AI service (AI["STATS_TIMEOUT"])
AI_STATS_TIMEOUT = 5


def _stats_number(value: Any) -> Decimal:
    try:
        return Decimal(str(value or 0))
    except Exception:  # noqa: BLE001 - whatever the service sent
        return Decimal(0)


@register.inclusion_tag('baton/ai_stats.html', takes_context=True)
def baton_ai_stats(context: Context) -> dict[str, Any]:
    """The use of Baton AI in the last 15 days, by feature and by day, and the
    credit left: {% baton_ai_stats %}, in the dashboard (baton/dashboard.html)."""
    from ..views import BATON_AI_API_BASE_PATH, get_baton_ai_headers

    headers, error_response = get_baton_ai_headers()
    if error_response is not None or headers is None:
        return ai_stats_error(_("Baton AI credentials are not configured."))
    try:
        response = requests.get(f"{BATON_AI_API_BASE_PATH.rstrip('/')}/stats/", headers=headers,
                                timeout=(get_config("AI") or {}).get("STATS_TIMEOUT", AI_STATS_TIMEOUT))
        data = response.json()
        if response.status_code != 200:
            return ai_stats_error(str(data.get("message") or "") or _("The statistics of Baton AI are not available."))
    except (requests.RequestException, ValueError, AttributeError):
        return ai_stats_error(_("The statistics of Baton AI are not available."))
    return ai_stats(data)


def _round_scale(value: Decimal) -> Decimal:
    """The top of the scale: the first round value (1, 1.5, 2, 2.5, 3, 4, 5,
    6, 8 × 10ⁿ) at least as high as the highest bar, so the labels of the
    axis read easily and the bars use most of the height."""
    if value <= 0:
        return Decimal(1)
    magnitude = Decimal(10) ** (value.adjusted())
    for step in (Decimal(1), Decimal("1.5"), Decimal(2), Decimal("2.5"), Decimal(3), Decimal(4),
                 Decimal(5), Decimal(6), Decimal(8), Decimal(10)):
        if value <= step * magnitude:
            return step * magnitude
    return Decimal(10) * magnitude


def ai_stats_error(message: str) -> dict[str, Any]:
    """The context of baton/ai_stats.html when the stats cannot be shown."""
    return {"error": message, "budget": None, "features": [], "days": [], "models": []}


def ai_stats(data: dict[str, Any], today: date | None = None) -> dict[str, Any]:
    """The context of baton/ai_stats.html from the answer of the service
    ({"budget", "translations": {"YYYY-MM-DD": {"count", "price"}}, …}): the
    totals by feature, the bars of the chart by day, the models in use."""
    result: dict[str, Any] = {"error": "", "budget": None, "features": [], "days": [], "models": []}
    today = today or date.today()
    days = [(today - timedelta(days=offset)).isoformat() for offset in range(STATS_DAYS - 1, -1, -1)]
    # by feature, then by day: (requests, cost)
    usage: list[dict[str, tuple[int, Decimal]]] = []
    for index, (key, label) in enumerate(STATS_FEATURES, start=1):
        series = data.get(key) or {}
        by_day = {}
        for day in days:
            entry = series.get(day) or {}
            by_day[day] = (int(_stats_number(entry.get("count"))), _stats_number(entry.get("price")))
        usage.append(by_day)
        result["features"].append({
            "index": index,
            "label": str(label),
            "calls": sum(calls for calls, _cost in by_day.values()),
            "cost": round(sum((cost for _calls, cost in by_day.values()), Decimal(0)), 2),
        })

    # the chart: an svg 300 wide, 100 high, without a script; a bar a day,
    # stacked by feature in the order of the table, on a round scale
    highest = max((sum((usage[i][day][1] for i in range(len(usage))), Decimal(0)) for day in days), default=Decimal(0))
    top = _round_scale(highest)
    width = Decimal(300) / STATS_DAYS
    for position, day in enumerate(days):
        segments, base = [], Decimal(100)
        for feature, by_day in zip(result["features"], usage):
            calls, cost = by_day[day]
            if cost <= 0:
                continue
            height = cost / top * 100
            base -= height
            segments.append({"index": feature["index"], "label": feature["label"], "calls": calls,
                             "cost": round(cost, 2), "y": round(base, 2), "height": round(height, 2)})
        result["days"].append({
            "day": day,
            "calls": sum(calls for calls, _cost in (by_day[day] for by_day in usage)),
            "cost": round(sum((cost for _calls, cost in (by_day[day] for by_day in usage)), Decimal(0)), 2),
            "x": round(width * position + 1, 2),
            "width": round(width - 2, 2),
            "segments": segments,
        })
    result["scale"] = [round(top, 2), round(top / 2, 2)] if highest else []
    result["budget"] = round(_stats_number(data.get("budget")), 2)
    result["total"] = round(sum((feature["cost"] for feature in result["features"]), Decimal(0)), 2)
    result["calls"] = sum(feature["calls"] for feature in result["features"])
    models = configured_models(get_config("AI") or {})
    result["models"] = [(label, models.get(f"{feature}_MODEL", "")) for feature, label in (
        ("TRANSLATIONS", _("Translations")), ("SUMMARIZATIONS", _("Summaries")), ("CORRECTIONS", _("Corrections")),
        ("VISION", _("Image alt texts")), ("TAG_SUGGESTIONS", _("Tag suggestions")), ("IMAGES", _("Image generation")),
    )]
    return result


@register.simple_tag(takes_context=True)
def baton_history_url(context: Context, opts: Any = None, app_label: str | None = None) -> str:
    """The history of the admin (baton.History) filtered by a model (its
    options) or by an app, for a superuser; empty for the others, and when
    BATON['HISTORY'] is off."""
    request = context.get("request")
    if request is None or not request.user.is_active or not request.user.is_superuser:
        return ""
    try:
        url = reverse("admin:baton_history_changelist")
    except NoReverseMatch:
        return ""
    if opts:
        from django.contrib.contenttypes.models import ContentType

        if opts.label_lower == "baton.history":
            return ""
        # the admin logs the proxies as themselves
        content_type = ContentType.objects.get_for_model(opts.model, for_concrete_model=False)
        return f"{url}?{urlencode({'content_type__id__exact': content_type.pk})}"
    if app_label:
        return f"{url}?{urlencode({'app': app_label})}"
    return url


@register.simple_tag
def baton_related_count(model_count: Any, opts: Any) -> list[tuple[Any, int]]:
    """The counts of the objects a deletion takes with it (Django's
    model_count), without the object deleted itself."""
    own = str(opts.verbose_name_plural)
    counts = []
    for name, count in model_count:
        if str(name) == own:
            count -= 1
        if count > 0:
            counts.append((name, count))
    return counts


@register.simple_tag
def baton_related_objects(deleted_objects: list[Any]) -> list[Any]:
    """What the deletion of an object takes with it: Django's list starts from
    the object (then its own related items, as a nested list); the items
    related in other ways (a generic relation) follow it at the top."""
    rest = list(deleted_objects[1:])
    if rest and isinstance(rest[0], list):
        return rest[0] + rest[1:]
    return rest
