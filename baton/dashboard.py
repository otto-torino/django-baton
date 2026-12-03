"""The tabs of the dashboard, the admin home, in place of the apps.

Analytics: a shared dashboard of Plausible, BATON['ANALYTICS']['PLAUSIBLE_URL'].
AI: the use of Baton AI, when its credentials are set, and the templates of
the project in BATON['AI']['DASHBOARD_TEMPLATES']; loaded when the tab opens
(AIDashboardView), so the admin home does not wait for Baton AI. Without any
of them the dashboard shows the apps, as before.
"""
from __future__ import annotations

from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from django.http import HttpRequest
from django.urls import NoReverseMatch, reverse
from django.utils.translation import gettext as _

from .config import get_config

# the height of the iframe of Plausible, in pixels, when ANALYTICS has no HEIGHT
PLAUSIBLE_HEIGHT = 1600


def ai_credentials_configured() -> bool:
    return bool(get_config("BATON_CLIENT_ID") and get_config("BATON_CLIENT_SECRET"))


def ai_dashboard_templates() -> list[str]:
    return list((get_config("AI") or {}).get("DASHBOARD_TEMPLATES") or [])


def plausible_embed(url: str) -> tuple[str, str]:
    """The address of a shared dashboard of Plausible to embed, with embed=true
    and without a theme (the page adds the one of the admin), and the script
    that resizes its iframe, from the same host: also a Plausible of our own."""
    parts = urlsplit(url)
    query = [(key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True)
             if key not in ("embed", "theme")]
    query.append(("embed", "true"))
    script = urlunsplit((parts.scheme, parts.netloc, "/js/embed.host.js", "", ""))
    return urlunsplit(parts._replace(query=urlencode(query))), script


def dashboard_tabs() -> list[dict[str, Any]]:
    """The tabs the dashboard shows, in order: Analytics, then AI."""
    tabs: list[dict[str, Any]] = []
    analytics = get_config("ANALYTICS") or {}
    if analytics.get("PLAUSIBLE_URL"):
        url, script = plausible_embed(analytics["PLAUSIBLE_URL"])
        tabs.append({
            "id": "analytics",
            "label": _("Analytics"),
            "icon": "chart-line",
            "plausible_url": url,
            "plausible_script": script,
            "height": int(analytics.get("HEIGHT") or PLAUSIBLE_HEIGHT),
        })
    if ai_credentials_configured() or ai_dashboard_templates():
        tabs.append({
            "id": "ai",
            "label": _("AI"),
            "icon": "sparkles",
            "url": reverse("baton-ai-dashboard"),
        })
    return tabs


# the models a user added objects to lately: "Add …" on the dashboard
QUICK_ADD = 4
QUICK_ADD_SCAN = 50


def quick_add(request: HttpRequest) -> list[dict[str, str]]:
    """Up to QUICK_ADD models the user added objects to lately (Django's log),
    most recent first, with the url of their add form: only the models of the
    admin the user may still add to."""
    from django.contrib.admin.models import ADDITION, LogEntry

    from .menu import model_icon
    from .switcher import model_admin_of

    user = getattr(request, "user", None)
    if user is None or not user.is_active or not user.is_staff:
        return []
    entries = (LogEntry.objects.filter(user_id=user.pk, action_flag=ADDITION, content_type__isnull=False)
               .select_related("content_type").order_by("-action_time")[:QUICK_ADD_SCAN])
    items: list[dict[str, str]] = []
    seen: set[int] = set()
    for entry in entries:
        content_type = entry.content_type
        if content_type is None or content_type.pk in seen:
            continue
        seen.add(content_type.pk)
        model = content_type.model_class()
        model_admin = model_admin_of(model) if model is not None else None
        if model is None or model_admin is None or not model_admin.has_add_permission(request):
            continue
        opts = model._meta
        try:
            url = reverse(f"{model_admin.admin_site.name}:{opts.app_label}_{opts.model_name}_add")
        except NoReverseMatch:
            continue
        items.append({
            "label": _("Add %(name)s") % {"name": opts.verbose_name},
            "url": url,
            "icon": model_icon(request, opts),
        })
        if len(items) == QUICK_ADD:
            break
    return items
