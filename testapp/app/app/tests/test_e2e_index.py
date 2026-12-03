from django.conf import settings
from django.test import override_settings

from .utils import PlaywrightTestCase

# the tabs of a project, in an order of its own: the apps last
EXAMPLE_TAB = {"label": "Overview", "template": "app/dashboard_example.html", "context": {"message": "From the tab."}}
NOTES_TAB = {"label": "Notes", "template": "app/dashboard_example.html", "context": {"title": "Notes"}}
APPS_TAB = {"label": "Applications", "apps": True}


def baton_settings(**baton):
    """The settings of the testapp, without the credentials of Baton AI that
    the environment may give, and with ``baton``."""
    return {**settings.BATON, "BATON_CLIENT_ID": None, "BATON_CLIENT_SECRET": None, **baton}


@override_settings(BATON=baton_settings())
class TestBatonIndex(PlaywrightTestCase):
    def setUp(self):
        super().setUp()
        self.login()
        self.wait_baton_ready()

    def test_navbar(self):
        site_name = self.page.locator("#site-name a")
        self.assertEqual(site_name.inner_html(), "Baton Test App")

    def test_content(self):
        page = self.page

        # page title
        page_title = page.locator("#content h1")
        self.assertEqual(page_title.inner_html(), "Baton administration")
        self.assertTrue(page_title.is_visible())

        # recent actions
        self.assertTrue(page.locator("#recent-actions-module").is_visible())

        self.assertEqual(page.locator("#content-main .module").count(), 3)

    def test_footer(self):
        links = self.page.locator("#footer .col-sm-4 p")
        self.assertEqual(links.count(), 3)
        # support
        self.assertEqual(
            links.nth(0).locator("a").get_attribute("href"),
            "mailto:mail@otto.to.it",
        )
        self.assertEqual(links.nth(0).inner_text().strip(), "help Support")
        # copyright
        self.assertEqual(
            links.nth(1).inner_text().strip(), "Copyright © 2026 Otto srl"
        )
        # powered by
        self.assertEqual(
            links.nth(2).inner_text().strip(),
            "Baton Test App · Developed by Otto srl",
        )


@override_settings(BATON=baton_settings(DASHBOARD_TABS=[EXAMPLE_TAB, NOTES_TAB, APPS_TAB]))
class TestBatonDashboardTabs(PlaywrightTestCase):
    def setUp(self):
        super().setUp()
        self.login()
        self.wait_baton_ready()

    def test_the_tabs_of_the_project(self):
        tabs = self.page.locator("[data-baton-dashboard] .nav-tabs .nav-link")
        self.assertEqual(tabs.all_inner_texts(), ["Overview", "Notes", "Applications"])
        # the template of the first tab, with the variables of the tab and of the page
        self.assertTrue(self.page.locator("#dashboard-overview").is_visible())
        self.assertIn("From the tab. Rendered for admin.", self.page.locator("#dashboard-overview").inner_text())
        self.assertFalse(self.page.locator("#dashboard-notes").is_visible())
        # the apps in their tab
        self.assertFalse(self.page.locator("#dashboard-applications .module[class*='app-']").first.is_visible())
        self.page.click("#dashboard-applications-tab")
        self.assertTrue(self.page.locator("#dashboard-applications .app-news").is_visible())
        # the recent actions stay on the side
        self.assertTrue(self.page.locator("#recent-actions-module").is_visible())

    def test_the_hash_keeps_the_tab(self):
        self.page.click("#dashboard-notes-tab")
        self.assertTrue(self.page.locator("#dashboard-notes").is_visible())
        self.assertFalse(self.page.locator("#dashboard-overview").is_visible())
        self.page.wait_for_url("**/admin/#dashboard-notes")

        self.page.reload()
        self.wait_baton_ready()
        self.assertEqual(self.page.locator("#dashboard-notes-tab").get_attribute("aria-selected"), "true")
        self.assertTrue(self.page.locator("#dashboard-notes").is_visible())

    def test_the_page_of_an_app_lists_its_models(self):
        self.page.goto(self.url("/admin/news/"))
        self.wait_baton_ready()
        self.assertEqual(self.page.locator("[data-baton-dashboard]").count(), 0)
        self.assertTrue(self.page.locator("#content-main .app-news").is_visible())

    @override_settings(BATON=baton_settings(DASHBOARD_TABS=[EXAMPLE_TAB]))
    def test_a_single_tab_has_no_bar_and_no_apps(self):
        self.page.reload()
        self.wait_baton_ready()
        self.assertEqual(self.page.locator("[data-baton-dashboard] .nav-tabs").count(), 0)
        self.assertTrue(self.page.locator("#dashboard-overview").is_visible())
        self.assertEqual(self.page.locator("#content-main .module[class*='app-']").count(), 0)
