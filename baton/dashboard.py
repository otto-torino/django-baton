"""The tabs of the dashboard, the admin home: the project declares them in
BATON['DASHBOARD_TABS'], in order, each with its label, an icon and its
content: a template of the project, or the apps ("apps": True). Baton has no
tab of its own and puts nothing in them. A "lazy" tab is loaded when it opens (DashboardTabView),
so the admin home does not wait for it. Without tabs the dashboard shows the
apps, as Django does.
"""
from __future__ import annotations

from typing import Any, TypedDict

from django.core.exceptions import ImproperlyConfigured
from django.http import HttpRequest
from django.urls import NoReverseMatch, reverse
from django.utils.text import slugify
from django.utils.translation import gettext as _

from .config import get_config

class DashboardTab(TypedDict):
    # the anchor of the tab in the address: from its label
    id: str
    label: str
    icon: str | None
    # the template of the project, None for the apps
    template: str | None
    apps: bool
    # the variables the tab gives its template
    context: dict[str, Any]
    # the address the tab is loaded from when it opens, None when it is in the page
    url: str | None


def ai_credentials_configured() -> bool:
    return bool(get_config("BATON_CLIENT_ID") and get_config("BATON_CLIENT_SECRET"))


def dashboard_tabs() -> list[DashboardTab]:
    """The tabs of BATON['DASHBOARD_TABS'], in their order; none, the apps."""
    tabs: list[DashboardTab] = []
    ids: set[str] = set()
    for index, tab in enumerate(get_config("DASHBOARD_TABS") or []):
        if not isinstance(tab, dict) or not tab.get("label"):
            raise ImproperlyConfigured(f"BATON['DASHBOARD_TABS'][{index}]: a tab needs a label.")
        apps = bool(tab.get("apps"))
        template = tab.get("template")
        if apps == bool(template):
            raise ImproperlyConfigured(
                f"BATON['DASHBOARD_TABS'][{index}]: a tab shows either a template or the apps (\"apps\": True)."
            )
        if apps and tab.get("lazy"):
            raise ImproperlyConfigured(f"BATON['DASHBOARD_TABS'][{index}]: the apps are in the page, not lazy.")
        label = str(tab["label"])
        # unique, also when two labels give the same slug or none
        base = slugify(label) or f"tab-{index + 1}"
        tab_id, n = base, 2
        while tab_id in ids:
            tab_id, n = f"{base}-{n}", n + 1
        ids.add(tab_id)
        tabs.append({
            "id": tab_id,
            "label": label,
            "icon": tab.get("icon"),
            "template": template,
            "apps": apps,
            "context": dict(tab.get("context") or {}),
            "url": reverse("baton-dashboard-tab", args=[index]) if tab.get("lazy") else None,
        })
    return tabs


def dashboard_tab(index: int) -> DashboardTab | None:
    """The tab at that place of BATON['DASHBOARD_TABS'], when it is lazy."""
    tabs = dashboard_tabs()
    if not 0 <= index < len(tabs) or tabs[index]["url"] is None:
        return None
    return tabs[index]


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
