from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonPinnedAndRecent(PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def setUp(self):
        super().setUp()
        self.login()
        self.wait_baton_ready()

    def visit(self, path):
        self.page.goto(self.url(path))
        self.wait_baton_ready()

    def section(self, label):
        return self.page.locator("#baton-personal .baton-menu-section").filter(
            has=self.page.locator(".b-nav-heading", has_text=label)
        )

    def test_recent_pages(self):
        self.visit("/en/admin/news/tag/")
        self.visit("/en/admin/news/news/1/change/")
        self.visit("/en/admin/news/news/")
        # the last ones visited, newest first, without the current page
        recent = self.section("Recent").locator(".b-nav-list .b-nav-label")
        expect(recent).to_have_text(["Glen Hansard", "Tags"])
        self.assertTrue(
            self.section("Recent").get_by_role("link", name="Tags").get_attribute("href").endswith("/en/admin/news/tag/")
        )

    def test_pin_and_unpin(self):
        page = self.page
        self.visit("/en/admin/news/news/")
        pin = page.locator("[data-baton-pin]")
        expect(pin).to_be_visible()
        expect(pin).to_have_attribute("aria-pressed", "false")
        pin.click()
        expect(pin).to_have_attribute("aria-pressed", "true")
        expect(self.section("Pinned").locator(".b-nav-list .b-nav-label")).to_have_text(["News"])
        # on every page, and in the palette
        self.visit("/en/admin/")
        expect(self.section("Pinned").locator(".b-nav-list .b-nav-label")).to_have_text(["News"])
        page.keyboard.press("Control+k")
        expect(page.locator(".b-palette-heading").first).to_have_text("Pinned")
        page.keyboard.press("Escape")
        # unpinned from the sidebar
        voice = self.section("Pinned").locator(".baton-personal-voice")
        voice.hover()
        voice.locator(".baton-unpin").click()
        expect(self.section("Pinned")).to_have_count(0)

    def test_no_pin_on_an_add_form(self):
        self.visit("/en/admin/news/news/add/")
        expect(self.page.locator("[data-baton-pin]")).to_have_count(0)

    def test_stored_icons_are_checked(self):
        page = self.page
        # something else on the page wrote the list: its markup is not trusted
        page.evaluate(
            """localStorage.setItem('baton-pinned', JSON.stringify([
                {url: '/en/admin/news/tag/', label: '<b>Tags</b>', icon: '<img src=x onerror="window.hacked=1">'},
                {url: 'javascript:alert(1)', label: 'bad'},
            ]))"""
        )
        self.visit("/en/admin/")
        voices = self.section("Pinned").locator(".b-nav-list .b-nav-label")
        expect(voices).to_have_text(["<b>Tags</b>"])
        self.assertIsNone(page.evaluate("window.hacked"))
        expect(self.section("Pinned").locator("img")).to_have_count(0)
