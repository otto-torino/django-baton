from django.test import override_settings
from playwright.sync_api import expect

from .test_views import WITHOUT_TABS
from .utils import PlaywrightTestCase


# the apps on the dashboard: without its tabs, whatever the environment gives
@override_settings(BATON=WITHOUT_TABS)
class TestBatonIndexMobile(PlaywrightTestCase):
    viewport = {"width": 480, "height": 600}

    def setUp(self):
        super().setUp()
        self.login()
        self.wait_baton_ready()

    def test_header(self):
        page = self.page
        # the button of the menu drawer
        expect(page.locator("[data-baton-sidebar-open]")).to_be_visible()
        # the logo of the site
        expect(page.locator("#header #site-name img:visible")).to_have_attribute("alt", "Baton Test App")
        # the user menu, behind the avatar
        page.click("#user-tools button[popovertarget]")
        menu = page.locator("#baton-user-menu")
        expect(menu).to_be_visible()
        expect(menu.locator("strong")).to_have_text("admin")
        expect(menu.locator("a.b-menu-item")).to_have_text(["View site", "Documentation", "Change password"])
        expect(menu.locator("[data-baton-theme]")).to_have_count(3)
        expect(menu.get_by_role("button", name="Log out")).to_be_visible()

    def test_content(self):
        page = self.page
        # a greeting, with the INDEX_TITLE above it
        page_title = page.locator("#content h1")
        self.assertRegex(page_title.inner_text().strip(), r"^Good (morning|afternoon|evening), admin!$")
        self.assertEqual(page.locator(".titles p").first.inner_text().strip(), "Baton administration")
        self.assertTrue(page_title.is_visible())
        self.assertTrue(page.locator("#recent-actions-module").is_visible())
        self.assertEqual(page.locator("#content-main .module").count(), 4)

    def test_footer(self):
        footer = self.page.locator("#footer .site-footer")
        self.assertEqual(
            footer.get_by_role("link", name="Support").get_attribute("href"),
            "mailto:mail@otto.to.it",
        )
        self.assertIn("Copyright © 2026 Otto srl", footer.inner_text())
        self.assertIn("Baton Test App · Developed by Otto srl", footer.inner_text())
