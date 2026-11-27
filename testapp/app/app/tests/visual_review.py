"""Screenshots of the key admin pages, for reviewing the UI by eye.

Not a test (no assertions besides the absence of JS errors), so its module
name keeps it out of the suite. Run it explicitly:

    BATON_SCREENSHOTS_DIR=/some/dir python manage.py test app.tests.visual_review

and it saves one png per page, theme and viewport in that directory. Set
BATON_SCREENSHOTS_PAGES to a comma-separated list of names to shoot only some.
"""

from __future__ import annotations

import os
from pathlib import Path

from .utils import PlaywrightTestCase

PAGES = {
    "dashboard": "/en/admin/",
    "changelist": "/en/admin/news/news/",
    "change": "/en/admin/news/news/1/change/",
    "add": "/en/admin/news/news/add/",
    "categories": "/en/admin/news/category/",
    "user": "/en/admin/auth/user/1/change/",
    "password": "/en/admin/password_change/",
    "history": "/en/admin/news/news/1/history/",
}

VIEWPORTS = {
    "desktop": {"width": 1440, "height": 900},
    "mobile": {"width": 390, "height": 844},
}


class VisualReview(PlaywrightTestCase):
    def setUp(self) -> None:
        super().setUp()
        directory = os.environ.get("BATON_SCREENSHOTS_DIR")
        if not directory:
            self.skipTest("set BATON_SCREENSHOTS_DIR")
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        only = os.environ.get("BATON_SCREENSHOTS_PAGES")
        self.pages = {
            name: path for name, path in PAGES.items() if not only or name in only.split(",")
        }

    def shoot(self, name: str, theme: str, viewport: str) -> None:
        self.page.screenshot(path=str(self.directory / f"{name}-{theme}-{viewport}.png"), full_page=True)

    def test_screenshots(self) -> None:
        for viewport_name, viewport in VIEWPORTS.items():
            for theme in ("light", "dark"):
                self.page.set_viewport_size(viewport)
                self.context.add_init_script(f"localStorage.setItem('baton-theme', '{theme}')")
                if not self.pages or "login" in os.environ.get("BATON_SCREENSHOTS_PAGES", "login"):
                    self.context.clear_cookies()
                    self.page.goto(self.url("/en/admin/login/"))
                    self.wait_baton_ready()
                    self.shoot("login", theme, viewport_name)
                self.login("/en/admin/")
                self.wait_baton_ready()
                for name, path in self.pages.items():
                    self.page.goto(self.url(path))
                    self.wait_baton_ready()
                    self.shoot(name, theme, viewport_name)
                self.context.clear_cookies()
