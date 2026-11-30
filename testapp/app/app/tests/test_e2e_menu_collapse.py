from django.conf import settings
from django.test import override_settings
from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonMenuCollapse(PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def setUp(self):
        super().setUp()
        self.login("/admin/news/news/")
        self.wait_baton_ready()

    def sidebar_width(self):
        return self.page.locator("#baton-sidebar").bounding_box()["width"]

    def test_collapse(self):
        page = self.page
        toggle = page.locator("[data-baton-sidebar-toggle]")
        expect(toggle).to_have_attribute("aria-expanded", "true")
        self.assertEqual(self.sidebar_width(), 288)
        toggle.click()
        expect(toggle).to_have_attribute("aria-expanded", "false")
        expect(toggle).to_have_attribute("title", "Expand sidebar")
        page.wait_for_function("document.getElementById('baton-sidebar').getBoundingClientRect().width === 56")
        # the labels are for screen readers only, the content starts after the rail
        self.assertEqual(page.locator("#content-start").bounding_box()["x"], 56)
        expect(page.locator("#baton-menu .b-nav-heading").first).to_have_css("height", "1px")
        # the choice is remembered
        page.reload()
        self.wait_baton_ready()
        self.assertEqual(page.evaluate("localStorage.getItem('baton-sidebar')"), "collapsed")
        self.assertEqual(self.sidebar_width(), 56)
        page.locator("[data-baton-sidebar-toggle]").click()
        page.wait_for_function("document.getElementById('baton-sidebar').getBoundingClientRect().width === 288")

    def test_a_voice_with_children_opens_a_flyout(self):
        page = self.page
        page.locator("[data-baton-sidebar-toggle]").click()
        branch = page.locator("details.baton-menu-branch", has=page.locator("summary", has_text="Authentication"))
        users = branch.locator("a", has_text="Users")
        expect(users).to_be_hidden()
        branch.locator("summary").click()
        expect(users).to_be_visible()
        # next to the rail
        self.assertGreater(users.bounding_box()["x"], 56)
        page.keyboard.press("Escape")
        expect(users).to_be_hidden()

    def test_the_active_voice_in_the_rail(self):
        page = self.page
        page.locator("[data-baton-sidebar-toggle]").click()
        current = page.locator('#baton-menu [aria-current="page"]')
        expect(current).to_be_visible()
        expect(current).to_have_attribute("title", "Articles")

    def test_menu_always_collapsed_is_the_default(self):
        baton = {**settings.BATON, "MENU_ALWAYS_COLLAPSED": True}
        with override_settings(BATON=baton):
            page = self.page
            page.evaluate("localStorage.removeItem('baton-sidebar')")
            page.reload()
            self.wait_baton_ready()
            self.assertEqual(self.sidebar_width(), 56)
            # until the user chooses
            page.locator("[data-baton-sidebar-toggle]").click()
            page.reload()
            self.wait_baton_ready()
            self.assertEqual(self.sidebar_width(), 288)

    def test_no_collapse_on_small_screens(self):
        self.page.set_viewport_size({"width": 800, "height": 900})
        expect(self.page.locator("[data-baton-sidebar-toggle]")).to_be_hidden()
