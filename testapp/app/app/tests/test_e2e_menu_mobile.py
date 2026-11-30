from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonMenuMobile(PlaywrightTestCase):
    viewport = {"width": 480, "height": 800}

    def setUp(self):
        super().setUp()
        self.login()
        self.wait_baton_ready()

    def sidebar_is_open(self):
        box = self.page.locator("#baton-sidebar").bounding_box()
        return box["x"] + box["width"] > 0

    def test_menu(self):
        page = self.page
        # a drawer, closed
        self.assertFalse(self.sidebar_is_open())
        # opened by the button of the header
        page.click("[data-baton-sidebar-open]")
        page.wait_for_function("document.documentElement.dataset.sidebarMobile === 'open'")
        page.wait_for_timeout(300)
        self.assertTrue(self.sidebar_is_open())
        expect(page.locator("#baton-menu .b-nav-heading")).to_have_text(["System", "News", "Tools"])
        # closed by its button
        page.locator(".baton-sidebar-footer [data-baton-sidebar-close]").click()
        page.wait_for_timeout(300)
        self.assertFalse(self.sidebar_is_open())
        # and by Escape
        page.click("[data-baton-sidebar-open]")
        page.wait_for_timeout(300)
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        self.assertFalse(self.sidebar_is_open())

    def test_a_voice_leads_to_its_page(self):
        page = self.page
        page.click("[data-baton-sidebar-open]")
        page.wait_for_timeout(300)
        page.locator("#baton-menu").get_by_role("link", name="Tags").click()
        self.wait_baton_ready()
        self.assertTrue(page.url.endswith("/en/admin/news/tag/"))
        # the drawer is closed on the new page
        self.assertFalse(self.sidebar_is_open())
