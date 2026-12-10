from django.conf import settings
from django.test import override_settings
from playwright.sync_api import expect

from .utils import PlaywrightTestCase, app_menu

APP_MENU = app_menu()


def long_menu() -> dict:
    """A menu longer than a short window: many links, then an app voice."""
    baton = app_menu()
    links = [{"type": "free", "label": f"Link {n}", "url": f"/admin/?link={n}", "icon": "link-2"} for n in range(1, 16)]
    system = baton["MENU"][0]
    return {**baton, "MENU": ({**system, "children": [*links, *system["children"]]},)}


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

    @override_settings(BATON=APP_MENU)
    def test_a_voice_with_children_opens_a_flyout(self):
        page = self.page
        # a menu with an app voice (the testapp has none)
        page.goto(self.url("/en/admin/"))
        self.wait_baton_ready()
        page.locator("[data-baton-sidebar-toggle]").click()
        branch = page.locator("details.baton-menu-branch", has=page.locator("summary", has_text="Authentication"))
        groups = branch.locator("a", has_text="Groups")
        expect(groups).to_be_hidden()
        branch.locator("summary").click()
        expect(groups).to_be_visible()
        # next to the rail
        self.assertGreater(groups.bounding_box()["x"], 56)
        page.keyboard.press("Escape")
        expect(groups).to_be_hidden()

    @override_settings(BATON=long_menu())
    def test_a_long_menu_in_the_rail(self):
        page = self.page
        page.set_viewport_size({"width": 1400, "height": 400})
        page.goto(self.url("/en/admin/"))
        self.wait_baton_ready()
        toggle = page.locator("[data-baton-sidebar-toggle]")
        toggle.click()
        page.wait_for_function("document.getElementById('baton-sidebar').getBoundingClientRect().width === 56")
        # the rail scrolls, below it the toggle can still be clicked
        self.assertTrue(page.evaluate("""() => {
          const scroll = document.querySelector('.baton-sidebar-scroll')
          const box = document.querySelector('[data-baton-sidebar-toggle]').getBoundingClientRect()
          const hit = document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2)
          return scroll.scrollHeight > scroll.clientHeight && box.bottom <= innerHeight
            && Boolean(hit?.closest('[data-baton-sidebar-toggle]'))
        }"""))
        # the last voice: its flyout is next to it, in the window
        branch = page.locator("details.baton-menu-branch", has=page.locator("summary", has_text="Authentication"))
        branch.locator("summary").scroll_into_view_if_needed()
        branch.locator("summary").click()
        groups = branch.locator("a", has_text="Groups")
        expect(groups).to_be_visible()
        box = groups.bounding_box()
        self.assertGreater(box["x"], 56)
        self.assertLessEqual(box["y"] + box["height"], 400)
        # the rail scrolls its voice out of sight: the flyout closes
        page.evaluate("document.querySelector('.baton-sidebar-scroll').scrollTop = 0")
        expect(groups).to_be_hidden()
        toggle.click()
        page.wait_for_function("document.getElementById('baton-sidebar').getBoundingClientRect().width === 288")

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
