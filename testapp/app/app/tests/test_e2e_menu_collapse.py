from django.conf import settings
from django.test import override_settings
from playwright.sync_api import expect

from .utils import PlaywrightTestCase, app_menu

APP_MENU = app_menu()


def long_menu() -> dict:
    """A menu longer than a short window, with no titles: many links, then an
    app voice, each an icon of the rail."""
    baton = app_menu()
    links = [{"type": "free", "label": f"Link {n}", "url": f"/admin/?link={n}", "icon": "link-2"} for n in range(1, 16)]
    return {**baton, "MENU": (*links, *baton["MENU"][0]["children"])}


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
        # the content starts after the rail; a section is the icon of its
        # title, its voices are hidden
        self.assertEqual(page.locator("#content-start").bounding_box()["x"], 56)
        news = page.locator("details.baton-menu-group[data-baton-section=news]")
        expect(news.locator(":scope > summary")).to_be_visible()
        expect(news.locator(":scope > summary .b-nav-label")).to_have_css("width", "1px")
        expect(news.get_by_role("link", name="Tags")).to_be_hidden()
        # the choice is remembered
        page.reload()
        self.wait_baton_ready()
        self.assertEqual(page.evaluate("localStorage.getItem('baton-sidebar')"), "collapsed")
        self.assertEqual(self.sidebar_width(), 56)
        page.locator("[data-baton-sidebar-toggle]").click()
        page.wait_for_function("document.getElementById('baton-sidebar').getBoundingClientRect().width === 288")

    def test_a_section_opens_a_flyout(self):
        page = self.page
        page.locator("[data-baton-sidebar-toggle]").click()
        news = page.locator("details.baton-menu-group[data-baton-section=news]")
        system = page.locator("details.baton-menu-group[data-baton-section=system]")
        tags = news.get_by_role("link", name="Tags")
        news.locator(":scope > summary").click()
        expect(tags).to_be_visible()
        # next to the rail, with the title of the section
        self.assertGreater(tags.bounding_box()["x"], 56)
        expect(news.locator(".b-nav-flyout-title")).to_have_text("News")
        # one at a time
        system.locator(":scope > summary").click()
        expect(tags).to_be_hidden()
        expect(system.get_by_role("link", name="Users")).to_be_visible()
        # a click elsewhere closes it, Escape too
        page.locator("#content-start").click(position={"x": 600, "y": 400})
        expect(system.get_by_role("link", name="Users")).to_be_hidden()
        news.locator(":scope > summary").click()
        expect(tags).to_be_visible()
        page.keyboard.press("Escape")
        expect(tags).to_be_hidden()
        # the sidebar expanded again: the sections as they were
        page.locator("[data-baton-sidebar-toggle]").click()
        expect(tags).to_be_visible()
        expect(system.get_by_role("link", name="Users")).to_be_visible()

    @override_settings(BATON=APP_MENU)
    def test_a_voice_with_children_in_a_flyout(self):
        page = self.page
        # a menu with an app voice (the testapp has none)
        page.goto(self.url("/en/admin/"))
        self.wait_baton_ready()
        page.locator("[data-baton-sidebar-toggle]").click()
        page.locator("details.baton-menu-group[data-baton-section=system] > summary").click()
        branch = page.locator("details.baton-menu-branch", has=page.locator("summary", has_text="Authentication"))
        groups = branch.locator("a", has_text="Groups")
        # it opens inside the flyout of its section
        expect(branch.locator("summary")).to_be_visible()
        if not branch.evaluate("details => details.open"):
            branch.locator("summary").click()
        expect(groups).to_be_visible()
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

    def test_the_active_section_in_the_rail(self):
        page = self.page
        page.locator("[data-baton-sidebar-toggle]").click()
        current = page.locator("#baton-menu .baton-menu-section.is-active > details > summary")
        expect(current).to_be_visible()
        expect(current).to_have_attribute("title", "News")
        expect(current).not_to_have_css("background-color", "rgba(0, 0, 0, 0)")
        # the page itself is in its flyout
        current.click()
        expect(page.locator('#baton-menu [aria-current="page"]')).to_have_attribute("title", "Articles")
        expect(page.locator('#baton-menu [aria-current="page"]')).to_be_visible()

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
