"""The tabs of the dashboard, the admin home: the project declares them in
BATON['DASHBOARD_TABS'], in order, each with its label, an icon and its
content: a template of the project, or the apps ("apps": True). Baton has no
tab of its own and puts nothing in them. A "lazy" tab is loaded when it opens (DashboardTabView),
so the admin home does not wait for it. Without tabs the dashboard shows the
apps, as Django does. A tab can be for some users only: "perms" (one of them
is enough, as in the MENU) and "visible" (a function of the request, or its
dotted path); a user who may see none of the tabs gets the apps.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any, TypedDict

from django.core.exceptions import ImproperlyConfigured
from django.http import HttpRequest
from django.urls import NoReverseMatch, reverse
from django.utils.module_loading import import_string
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


def _all_tabs() -> list[tuple[DashboardTab, dict[str, Any]]]:
    """Every tab of BATON['DASHBOARD_TABS'] with its configuration, in their
    order, whoever asks: the ids do not change with the tabs a user sees."""
    tabs: list[tuple[DashboardTab, dict[str, Any]]] = []
    ids: set[str] = set()
    for index, tab in enumerate(get_config("DASHBOARD_TABS") or []):
        where = f"BATON['DASHBOARD_TABS'][{index}]"
        if not isinstance(tab, dict) or not tab.get("label"):
            raise ImproperlyConfigured(f"{where}: a tab needs a label.")
        apps = bool(tab.get("apps"))
        template = tab.get("template")
        if apps == bool(template):
            raise ImproperlyConfigured(f"{where}: a tab shows either a template or the apps (\"apps\": True).")
        if apps and tab.get("lazy"):
            raise ImproperlyConfigured(f"{where}: the apps are in the page, not lazy.")
        perms = tab.get("perms")
        if perms is not None and (
            isinstance(perms, str) or not isinstance(perms, (list, tuple)) or not all(isinstance(p, str) for p in perms)
        ):
            raise ImproperlyConfigured(f"{where}: \"perms\" is a list of permissions, e.g. [\"news.view_news\"].")
        visible = tab.get("visible")
        if visible is not None and not (callable(visible) or isinstance(visible, str)):
            raise ImproperlyConfigured(f"{where}: \"visible\" is a function of the request, or its dotted path.")
        label = str(tab["label"])
        # unique, also when two labels give the same slug or none
        base = slugify(label) or f"tab-{index + 1}"
        tab_id, n = base, 2
        while tab_id in ids:
            tab_id, n = f"{base}-{n}", n + 1
        ids.add(tab_id)
        tabs.append(({
            "id": tab_id,
            "label": label,
            "icon": tab.get("icon"),
            "template": template,
            "apps": apps,
            "context": dict(tab.get("context") or {}),
            "url": reverse("baton-dashboard-tab", args=[index]) if tab.get("lazy") else None,
        }, tab))
    return tabs


def _visible_to(tab: dict[str, Any], request: HttpRequest | None, index: int) -> bool:
    """Whether the user of the request may see the tab: one of its "perms", and
    its "visible" says so. Without a request, only the tabs for everyone."""
    perms, visible = tab.get("perms"), tab.get("visible")
    if perms is None and visible is None:
        return True
    if request is None:
        return False
    if perms is not None and not any(request.user.has_perm(perm) for perm in perms):
        return False
    if visible is not None:
        if isinstance(visible, str):
            try:
                visible = import_string(visible)
            except ImportError as error:
                raise ImproperlyConfigured(f"BATON['DASHBOARD_TABS'][{index}]: \"visible\": {error}") from error
        check: Callable[[HttpRequest], Any] = visible
        return bool(check(request))
    return True


def dashboard_tabs(request: HttpRequest | None = None) -> list[DashboardTab]:
    """The tabs of BATON['DASHBOARD_TABS'] the user of the request may see, in
    their order; none, the apps."""
    return [tab for index, (tab, config) in enumerate(_all_tabs()) if _visible_to(config, request, index)]


def dashboard_tab(index: int, request: HttpRequest | None = None) -> DashboardTab | None:
    """The tab at that place of BATON['DASHBOARD_TABS'], when it is lazy and
    the user of the request may see it."""
    tabs = _all_tabs()
    if not 0 <= index < len(tabs):
        return None
    tab, config = tabs[index]
    if tab["url"] is None or not _visible_to(config, request, index):
        return None
    return tab


# the models a user added objects to lately: "Add …" on the dashboard
QUICK_ADD = 4
QUICK_ADD_SCAN = 50


def quick_add(request: HttpRequest) -> list[dict[str, str]]:
    """Up to QUICK_ADD models the user added objects to lately (Django's log),
    most recent first, with the url of their add form: only the models of the
    admin the user may still add to, and that the index shows."""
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
        # not a model the index hides (get_model_perms all False, as Django's
        # index reads it): its add form is reached from elsewhere, e.g. a popup
        if not any(model_admin.get_model_perms(request).values()):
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
