"""The screenshots of the README and of the docs (docs/screenshots/).

Not a test, so its module name keeps it out of the suite. It shoots the pages
on the data of the e2e fixture, the same at each run, and calls no external
service. Run it from testapp/app when the UI changes, then look at the images
before committing them:

    BATON_DOCS_SCREENSHOTS=1 python manage.py test --noinput app.tests.docs_screenshots

BATON_DOCS_SCREENSHOTS_DIR saves them elsewhere (default: docs/screenshots of
the repository).
"""

from __future__ import annotations

import os
from pathlib import Path

from django.conf import settings
from django.test import override_settings

from .utils import PlaywrightTestCase

DEFAULT_DIR = Path(__file__).resolve().parents[4] / "docs" / "screenshots"

# Baton AI on (its buttons in the forms) with credentials that are never used:
# the static catalog of the models needs no request. No Analytics.
BATON = {
    **settings.BATON,
    "BATON_CLIENT_ID": "docs",
    "BATON_CLIENT_SECRET": "docs",
    "AI": {**settings.BATON.get("AI", {}), "DYNAMIC_MODELS": False},
    "ANALYTICS": None,
}
# the dashboard as a project without Baton AI: the apps, not its tab
BATON_WITHOUT_AI = {**BATON, "BATON_CLIENT_ID": None, "BATON_CLIENT_SECRET": None}
# the AI tab with the stats on made-up data (as BATON_AI_DEMO in settings.py)
BATON_AI_DEMO = {**BATON_WITHOUT_AI, "AI": {**BATON["AI"], "DASHBOARD_TEMPLATES": ["baton/ai_stats_demo.html"]}}


@override_settings(BATON=BATON)
class DocsScreenshots(PlaywrightTestCase):
    viewport = {"width": 1440, "height": 860}

    def setUp(self) -> None:
        super().setUp()
        if not os.environ.get("BATON_DOCS_SCREENSHOTS"):
            self.skipTest("set BATON_DOCS_SCREENSHOTS=1")
        self.directory = Path(os.environ.get("BATON_DOCS_SCREENSHOTS_DIR") or DEFAULT_DIR)
        self.directory.mkdir(parents=True, exist_ok=True)

    def recent_actions(self) -> None:
        """What the admin did lately (the fixture has no log): the recent
        actions of the dashboard, and its "Add …" for the models added to."""
        from django.contrib.admin.models import ADDITION, CHANGE, LogEntry
        from django.contrib.auth import get_user_model
        from django.contrib.contenttypes.models import ContentType
        from news.models import Category, News, Tag

        admin = get_user_model().objects.get(username="admin")
        for model, obj, flag in ((Tag, Tag.objects.order_by("pk").first(), ADDITION),
                                 (Category, Category.objects.order_by("pk").first(), ADDITION),
                                 (News, News.objects.get(pk=2), CHANGE),
                                 (News, News.objects.get(pk=1), CHANGE),
                                 (News, News.objects.get(pk=3), ADDITION)):
            LogEntry.objects.create(user=admin, content_type=ContentType.objects.get_for_model(model),
                                    object_id=str(obj.pk), object_repr=str(obj), action_flag=flag,
                                    change_message="[]")

    def go(self, path: str) -> None:
        self.page.goto(self.url(path))
        self.wait_baton_ready()
        self.page.wait_for_load_state("networkidle")

    def settle(self, selector: str | None = None) -> None:
        """The animations of the page (or of an element) finished, the mouse out of the way."""
        self.page.mouse.move(0, self.viewport["height"] - 1)
        target = f"document.querySelector({selector!r})" if selector else "document"
        self.page.evaluate(f"Promise.all({target}.getAnimations({{subtree: true}}).map((a) => a.finished))")
        self.page.wait_for_timeout(150)

    def shoot(self, name: str, selector: str | None = None) -> None:
        target = self.page.locator(selector) if selector else self.page
        target.screenshot(path=str(self.directory / f"{name}.png"))

    def test_screenshots(self) -> None:
        page = self.page

        # the login, before signing in: the focus on the username
        self.go("/en/admin/login/")
        self.settle()
        self.shoot("login-light")
        self.login("/en/admin/news/news/")
        self.wait_baton_ready()

        # the list with a row selected: the bar of the bulk actions
        self.go("/en/admin/news/news/")
        page.locator("#result_list tbody input.action-select").first.check()
        self.settle()
        self.shoot("changelist-light")

        # the filters drawer
        self.go("/en/admin/news/news/")
        page.click(".changelist-filter-toggler")
        self.settle("#changelist-filter")
        self.shoot("filters-light")

        # a change form, its tabs
        self.go("/en/admin/news/news/3/change/")
        self.settle()
        self.shoot("changeform-light")

        # the command palette on a change form: pages, add, commands and the
        # results of SEARCH_FIELD (before the recent actions, which would come first)
        self.go("/en/admin/news/news/1/change/")
        page.keyboard.press("Control+k")
        page.keyboard.type("art")
        page.locator(".b-palette-heading", has_text="Search results").wait_for()
        self.settle("#baton-palette")
        self.shoot("palette-light")
        page.keyboard.press("Escape")

        # a theme: its change form shows the page in it
        self.go("/en/admin/baton/batontheme/1/change/")
        self.settle()
        self.shoot("theme-light")

        # the dashboard, dark: the recent actions, "Add …" for the models added to
        self.recent_actions()
        with override_settings(BATON=BATON_WITHOUT_AI):
            page.evaluate("localStorage.setItem('baton-theme', 'dark')")
            self.go("/en/admin/")
            self.settle()
            self.shoot("dashboard-dark")
            page.evaluate("localStorage.setItem('baton-theme', 'light')")

        # the stats of Baton AI on made-up data (the dates under the chart are
        # the ones of the day it is shot)
        with override_settings(BATON=BATON_AI_DEMO):
            self.go("/en/admin/")
            page.locator(".baton-ai-stats").wait_for()
            self.settle()
            self.shoot("ai-stats-light", ".baton-ai-stats")
