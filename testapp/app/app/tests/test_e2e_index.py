import re

from django.test import override_settings
from playwright.sync_api import expect

from .test_views import WITH_TABS, WITHOUT_TABS
from .utils import PlaywrightTestCase

# a Plausible that does not answer: the tests make no request outside
UNREACHABLE_PLAUSIBLE = {"PLAUSIBLE_URL": "http://127.0.0.1:9/share/example.com?auth=token"}


# the apps on the dashboard: without the tabs, whatever the environment gives
@override_settings(BATON=WITHOUT_TABS)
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


@override_settings(BATON=WITHOUT_TABS)
class TestBatonDashboardWidgets(PlaywrightTestCase):
    """The widgets of the project above the apps (the testapp's baton/dashboard.html)."""

    def test_widgets_above_the_apps(self):
        self.login("/admin/")
        self.wait_baton_ready()
        page = self.page
        cards = page.locator("#news-counts-title + div .b-card")
        expect(cards).to_have_count(3)
        expect(cards.first.locator("a")).to_have_attribute("href", "/en/admin/news/news/?status__exact=1")
        # above the apps, and only on the dashboard, not on the index of an app
        widgets, apps = page.locator("#news-counts-title").bounding_box(), page.locator(".b-app-card").first.bounding_box()
        self.assertLess(widgets["y"], apps["y"])
        page.goto(f"{self.live_server_url}/admin/news/")
        expect(page.locator("#news-counts-title")).to_have_count(0)


class TestBatonDashboardTabs(PlaywrightTestCase):
    """The tabs Analytics and AI in place of the apps (baton/dashboard.py)."""

    def test_analytics_and_ai(self):
        with self.settings(BATON={**WITH_TABS, "ANALYTICS": UNREACHABLE_PLAUSIBLE}):
            self.login("/admin/")
            self.wait_baton_ready()
            page = self.page
            tabs = page.locator(".baton-dashboard-tabs [role=tab]")
            expect(tabs).to_have_text(["Analytics", "AI"])
            expect(page.locator(".b-app-card")).to_have_count(0)
            # the widgets of the project stay above the tabs
            expect(page.locator("#news-counts-title")).to_be_visible()

            # Plausible in the theme of the admin, also when it changes
            iframe = page.locator("iframe[data-baton-plausible]")
            expect(iframe).to_have_attribute("src", re.compile(r"auth=token&embed=true&theme=light$"))
            expect(iframe).to_have_attribute("style", re.compile("height: 1600px"))
            page.evaluate("Baton.theme.setPreference('dark')")
            expect(iframe).to_have_attribute("src", re.compile(r"theme=dark$"))

            # the AI tab is loaded when it opens, and it stays open on reload
            expect(page.locator("[data-baton-src]")).not_to_have_attribute("data-baton-loaded", "true")
            tabs.nth(1).click()
            expect(page.locator("#ai-dashboard-example-title")).to_be_visible()
            self.assertTrue(page.url.endswith("#ai"))
            expect(iframe).to_be_hidden()
            page.reload()
            self.wait_baton_ready()
            expect(page.locator("#ai-dashboard-example-title")).to_be_visible()

    def test_a_tab_alone(self):
        with self.settings(BATON={**WITHOUT_TABS, "AI": WITH_TABS["AI"]}):
            self.login("/admin/")
            self.wait_baton_ready()
            page = self.page
            # no bar, the AI tab loaded at once
            expect(page.locator(".baton-dashboard-tabs [role=tablist]")).to_have_count(0)
            expect(page.locator("#ai-dashboard-example-title")).to_be_visible()
            expect(page.locator(".b-app-card")).to_have_count(0)
