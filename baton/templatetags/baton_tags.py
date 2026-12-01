from __future__ import annotations

import json
import time
import hmac
import base64
import hashlib
import warnings
from typing import Any, cast

import requests
from decimal import Decimal
from django.urls import reverse
from urllib.parse import urlencode
from django.contrib.admin.utils import quote
from django.urls import NoReverseMatch
from django import template
from django.template import Context
from django.utils.safestring import SafeString, mark_safe
from django.utils.text import capfirst
from django.utils.translation import get_language
from django.conf import settings
from django.core.exceptions import FieldDoesNotExist, ImproperlyConfigured
from django.utils.module_loading import import_string


from ..config import DEFAULT_CORRECTION_SELECTORS, get_config
from ..ai import AIModels
from ..i18n import js_catalog
from ..icons import render_icon
from ..menu import _path_without_language, app_list, model_icon, page_icon, sidebar_menu, url_icons
from ..palette import palette_data
from ..switcher import model_admin_of, object_choices
from ..theme import get_theme, theme_css, theme_extra_css, theme_variables_css

register = template.Library()

def get_ai_models(ai_config: dict[str, Any]) -> dict[str, Any]:
    models_hook = ai_config.get("MODELS")
    if models_hook: # function hook
        fn = import_string(models_hook)
        models = fn()
        translations_model = models.get('TRANSLATIONS_MODEL', AIModels.BATON_GPT_4O_MINI)
        summarizations_model = models.get('SUMMARIZATIONS_MODEL', AIModels.BATON_GPT_4O_MINI)
        corrections_model = models.get('CORRECTIONS_MODEL', AIModels.BATON_GPT_4O_MINI)
        images_model = models.get('IMAGES_MODEL', AIModels.BATON_GPT_IMAGE_1_5)
        vision_model = models.get('VISION_MODEL', AIModels.BATON_GPT_4O_MINI)
        tag_suggestions_model = models.get('TAG_SUGGESTIONS_MODEL', AIModels.BATON_GPT_4O_MINI)
    else: # config
        translations_model = ai_config.get('TRANSLATIONS_MODEL', AIModels.BATON_GPT_4O_MINI)
        summarizations_model = ai_config.get('SUMMARIZATIONS_MODEL', AIModels.BATON_GPT_4O_MINI)
        corrections_model = ai_config.get('CORRECTIONS_MODEL', AIModels.BATON_GPT_4O_MINI)
        images_model = ai_config.get('IMAGES_MODEL', AIModels.BATON_GPT_IMAGE_1_5)
        vision_model = ai_config.get('VISION_MODEL', AIModels.BATON_GPT_4O_MINI)
        tag_suggestions_model = ai_config.get('TAG_SUGGESTIONS_MODEL', AIModels.BATON_GPT_4O_MINI)

    models = {
        'TRANSLATIONS_MODEL': translations_model,
        'SUMMARIZATIONS_MODEL': summarizations_model,
        'CORRECTIONS_MODEL': corrections_model,
        'IMAGES_MODEL': images_model,
        'VISION_MODEL': vision_model,
        'TAG_SUGGESTIONS_MODEL': tag_suggestions_model,
    }
    return {name: replace_retired_model(name, model) for name, model in models.items()}


def replace_retired_model(name: str, model: str) -> str:
    """The model to use instead of one the provider retired, with a warning."""
    replacement = AIModels.retired_models.get(model)
    if replacement is None:
        return model
    warnings.warn(
        f"Baton AI: {name} {model} was retired by its provider, {replacement} is used instead",
        stacklevel=2,
    )
    return replacement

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
def baton_avatar(context: Context) -> str | None:
    """The url of the avatar of the user signed in, from BATON['AVATAR'] (a
    callable, or its dotted path, user -> url or None), or None: the initial."""
    user = context.get("user")
    avatar = get_config("AVATAR")
    if not avatar or not getattr(user, "is_authenticated", False):
        return None
    function = import_string(avatar) if isinstance(avatar, str) else avatar
    return function(user) or None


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
            "enableImageGeneration": ai_config.get('ENABLE_IMAGE_GENERATION', True),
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
        "menuAlwaysCollapsed": get_config('MENU_ALWAYS_COLLAPSED'),
        "menuSectionsAlwaysOpen": bool(get_config('MENU_SECTIONS_ALWAYS_OPEN')),
        "messagesToasts": get_config('MESSAGES_TOASTS'),
        "loginSplash": get_config('LOGIN_SPLASH'),
        "searchField": get_config('SEARCH_FIELD'),
        "forceTheme": get_config('FORCE_THEME'),
        "defaultLanguage": default_language,
        "otherLanguages": other_languages,
    }

    if conf['ai']['translationsModel'] not in AIModels.text_models:
        raise ImproperlyConfigured('Unsupported AI translation model %s' % conf['ai']['translationsModel'])

    if conf['ai']['correctionsModel'] not in AIModels.text_models:
        raise ImproperlyConfigured('Unsupported AI correction model %s' % conf['ai']['correctionsModel'])

    if conf['ai']['summarizationsModel'] not in AIModels.text_models:
        raise ImproperlyConfigured('Unsupported AI summarization model %s' % conf['ai']['summarizationsModel'])

    if conf['ai']['tagSuggestionsModel'] not in AIModels.tag_suggestion_models:
        raise ImproperlyConfigured('Unsupported AI tag suggestions model %s' % conf['ai']['tagSuggestionsModel'])

    if conf['ai']['imagesModel'] not in AIModels.image_models:
        raise ImproperlyConfigured('Unsupported AI image model %s' % conf['ai']['imagesModel'])

    return conf


@register.simple_tag
def baton_config_value(key: str) -> Any:
    return get_config(key)


@register.simple_tag
def baton_ai_credentials_configured() -> bool:
    """Whether the Baton AI credentials are set.

    The opt-in AI features (summarize, vision, tag suggestions) are wired in the
    change form only when this is true, so their buttons do not show up when the
    AI cannot be reached, consistently with translations and corrections.
    """
    return bool(get_config('BATON_CLIENT_ID') and get_config('BATON_CLIENT_SECRET'))


@register.simple_tag(takes_context=True)
def baton_theme(context: Context) -> dict[str, Any]:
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
    return {
        **theme,
        'editing': editing,
        'style': mark_safe(theme_css(theme)),
        'style_variables': mark_safe(theme_variables_css(theme)),
        'style_extra': mark_safe(theme_extra_css(theme)),
    }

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


@register.inclusion_tag('baton/ai_stats.html', takes_context=True)
def baton_ai_stats(context: Context) -> dict[str, Any]:
    user = context['user']

    error = False
    errorMessage: str | None = None
    status_code = 200
    budget: Decimal | int = 0
    translations = {}
    summarizations = {}
    corrections = {}
    vision = {}
    images = {}
    response_json = {}

    # Credentials may be unset (BATON absent, or client id/secret missing). In
    # that case degrade gracefully into the same error path the template already
    # renders, instead of crashing, consistently with get_baton_ai_headers.
    baton_settings = getattr(settings, "BATON", None) or {}
    client_id = baton_settings.get('BATON_CLIENT_ID')
    client_secret = baton_settings.get('BATON_CLIENT_SECRET')

    if not client_id or not client_secret:
        error = True
        errorMessage = "Missing BATON_CLIENT_ID or BATON_CLIENT_SECRET settings."
    else:
        # The API endpoint to communicate with
        url_post = "https://baton.sqrt64.it/api/v1/stats/"
        # url_post = "http://localhost:1323/api/v1/stats/"

        # A GET request to the API
        ts = str(int(time.time()))
        h = hmac.new(client_secret.encode('utf-8'), ts.encode('utf-8'), hashlib.sha256)
        sig = base64.b64encode(h.digest()).decode()

        try:
            response = requests.get(url_post, headers={
                'X-Client-Id': client_id,
                'X-Timestamp': ts,
                'X-Signature': sig,
            })

            status_code = response.status_code
            if status_code != 200:
                error = True
                try:
                    errorMessage = response.json().get('message', None)
                except Exception as e:
                    errorMessage = str(e)
            else:
                response_json = response.json()
                budget = round(Decimal(response_json.get('budget', 0.0)), 2)
                translations = response_json.get('translations', {})
                summarizations = response_json.get('summarizations', {})
                vision = response_json.get('vision', {})
                corrections = response_json.get('corrections', {})
                images = response_json.get('images', {})
        except Exception as e:
            errorMessage = str(e)
            error = True

    ai_config = get_config('AI') or {}
    ai_models = get_ai_models(ai_config)

    return {
        'user': user,
        'csp_nonce': context.get('csp_nonce'),
        'error': error,
        'error_message': errorMessage,
        'status_code': status_code,
        'budget': budget,
        'translations': translations,
        'summarizations': summarizations,
        'corrections': corrections,
        'vision': vision,
        'images': images,
        'translations_model': ai_models.get('TRANSLATIONS_MODEL', AIModels.BATON_GPT_4O_MINI),
        'corrections_model': ai_models.get('CORRECTIONS_MODEL', AIModels.BATON_GPT_4O_MINI),
        'summarizations_model': ai_models.get('SUMMARIZATIONS_MODEL', AIModels.BATON_GPT_4O_MINI),
        'images_model': ai_models.get('IMAGES_MODEL', AIModels.BATON_GPT_IMAGE_1_5),
        'vision_model': ai_models.get('VISION_MODEL', AIModels.BATON_GPT_4O_MINI),
    }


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
    if opts is not None:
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
