from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonIndex(PlaywrightTestCase):
    def setUp(self):
        super().setUp()
        self.login()
        self.wait_baton_ready()

    def test_navbar(self):
        site_name = self.page.locator("#header #site-name")
        # the logo of the light theme only
        expect(site_name.locator("img:visible")).to_have_count(1)
        expect(site_name.locator("img:visible")).to_have_attribute("src", "/static/baton/img/logo_dark.png")
        expect(site_name.locator("img:visible")).to_have_attribute("alt", "Baton Test App")
        self.assertTrue(site_name.get_attribute("href").endswith("/admin/"))

    def test_content(self):
        page = self.page

        # page title
        # a greeting, with the INDEX_TITLE above it
        page_title = page.locator("#content h1")
        self.assertRegex(page_title.inner_text().strip(), r"^Good (morning|afternoon|evening), admin!$")
        self.assertEqual(page.locator(".titles p").first.inner_text().strip(), "Baton administration")
        self.assertTrue(page_title.is_visible())

        # recent actions
        self.assertTrue(page.locator("#recent-actions-module").is_visible())

        # Accounts (the users of the testapp), Authentication, Baton, News
        self.assertEqual(page.locator("#content-main .module").count(), 4)

    def test_footer(self):
        footer = self.page.locator("#footer .site-footer")
        # support
        support = footer.get_by_role("link", name="Support")
        self.assertEqual(support.get_attribute("href"), "mailto:mail@otto.to.it")
        # copyright
        self.assertIn("Copyright © 2026 Otto srl", footer.inner_text())
        # powered by
        self.assertIn("Baton Test App · Developed by Otto srl", footer.inner_text())
