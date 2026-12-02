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

from django.urls import reverse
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
