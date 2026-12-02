from django.conf import settings
from django.test import override_settings

from .utils import PlaywrightTestCase

PLAUSIBLE_URL = "https://plausible.test/share/example.com?auth=abc"


def baton_settings(**baton):
    """The settings of the testapp, without the credentials of Baton AI that
    the environment may give, and with ``baton``."""
    return {**settings.BATON, "BATON_CLIENT_ID": None, "BATON_CLIENT_SECRET": None, **baton}


def ai_settings(**ai):
    return {**settings.BATON["AI"], **ai}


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


@override_settings(
    BATON=baton_settings(
        ANALYTICS={"PLAUSIBLE_URL": PLAUSIBLE_URL},
        AI=ai_settings(DASHBOARD_TEMPLATES=["app/dashboard_ai.html"]),
    )
)
class TestBatonDashboardTabs(PlaywrightTestCase):
    def setUp(self):
        super().setUp()
        # Plausible answers with an empty dashboard and an empty script
        self.page.route(
            "https://plausible.test/**",
            lambda route: route.fulfill(
                status=200,
                body="",
                content_type="text/javascript" if route.request.url.endswith(".js") else "text/html",
            ),
        )
        self.login()
        self.wait_baton_ready()

    def frame_src(self):
        return self.page.locator("#analytics iframe").get_attribute("src")

    def test_the_tabs_replace_the_apps(self):
        tabs = self.page.locator("[data-baton-dashboard] .nav-tabs .nav-link")
        self.assertEqual(tabs.all_inner_texts(), ["Analytics", "AI"])
        self.assertEqual(self.page.locator("#content-main .module[class*='app-']").count(), 0)
        self.assertTrue(self.page.locator("#analytics").is_visible())
        self.assertFalse(self.page.locator("#ai").is_visible())
        # the recent actions stay on the side
        self.assertTrue(self.page.locator("#recent-actions-module").is_visible())

    def test_plausible_follows_the_theme(self):
        theme = self.page.evaluate("document.documentElement.getAttribute('data-bs-theme')")
        self.assertEqual(self.frame_src(), f"{PLAUSIBLE_URL}&embed=true&theme={theme}")
        self.assertEqual(
            self.page.locator('script[src="https://plausible.test/js/embed.host.js"]').count(), 1
        )

        other = "light" if theme == "dark" else "dark"
        self.page.evaluate(f"document.documentElement.setAttribute('data-bs-theme', '{other}')")
        self.page.wait_for_function(
            f"document.querySelector('#analytics iframe').src.endsWith('theme={other}')"
        )

    def test_the_hash_keeps_the_tab(self):
        self.page.click("#ai-tab")
        self.assertTrue(self.page.locator("#dashboard-ai-notes").is_visible())
        self.assertFalse(self.page.locator("#analytics").is_visible())
        self.page.wait_for_url("**/admin/#ai")

        self.page.reload()
        self.wait_baton_ready()
        self.assertEqual(self.page.locator("#ai-tab").get_attribute("aria-selected"), "true")
        self.assertTrue(self.page.locator("#dashboard-ai-notes").is_visible())
        self.assertIn("Rendered for admin.", self.page.locator("#dashboard-ai-notes").inner_text())

    def test_the_page_of_an_app_lists_its_models(self):
        self.page.goto(self.url("/admin/news/"))
        self.wait_baton_ready()
        self.assertEqual(self.page.locator("[data-baton-dashboard]").count(), 0)
        self.assertTrue(self.page.locator("#content-main .app-news").is_visible())

    @override_settings(BATON=baton_settings(AI=ai_settings(DASHBOARD_TEMPLATES=["app/dashboard_ai.html"])))
    def test_a_single_tab_has_no_bar(self):
        self.page.reload()
        self.wait_baton_ready()
        self.assertEqual(self.page.locator("[data-baton-dashboard] .nav-tabs").count(), 0)
        self.assertTrue(self.page.locator("#dashboard-ai-notes").is_visible())
