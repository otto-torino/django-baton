from django.conf import settings
from django.test import override_settings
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

    def open_section(self, label):
        self.section(label).locator("summary").click()
        # remembered on the toggle event, which comes a moment after the click
        key = label.lower()
        self.page.wait_for_function(f"JSON.parse(localStorage.getItem('baton-sections') || '{{}}')['{key}'] === true")

    def test_recent_pages(self):
        self.visit("/en/admin/news/tag/")
        self.visit("/en/admin/news/news/1/change/")
        self.visit("/en/admin/news/news/")
        # closed at first
        expect(self.section("Recent").locator("details")).not_to_have_attribute("open", "")
        self.open_section("Recent")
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
        muted = pin.evaluate("b => getComputedStyle(b).color")
        pin.click()
        expect(pin).to_have_attribute("aria-pressed", "true")
        # it shows: another color, a background (after the transition of the button)
        expect(pin).not_to_have_css("color", muted)
        expect(pin).not_to_have_css("background-color", "rgba(0, 0, 0, 0)")
        expect(self.section("Pinned").locator(".b-nav-list .b-nav-label")).to_have_text(["Articles"])
        # on every page, and in the palette
        self.visit("/en/admin/")
        expect(self.section("Pinned").locator(".b-nav-list .b-nav-label")).to_have_text(["Articles"])
        page.keyboard.press("Control+k")
        expect(page.locator(".b-palette-heading").first).to_have_text("Pinned")
        page.keyboard.press("Escape")
        # unpinned from the sidebar, once its section is open; the section
        # stays as the user left it
        self.open_section("Pinned")
        self.visit("/en/admin/")
        expect(self.section("Pinned").locator("details")).to_have_attribute("open", "")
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
            """localStorage.setItem(`baton-pinned:${document.getElementById('baton-personal').dataset.batonUser}`, JSON.stringify([
                // an object, not a page of the menu: its stored name is shown
                {url: '/en/admin/news/tag/1/change/', label: '<b>Tags</b>', icon: '<img src=x onerror="window.hacked=1">'},
                {url: 'javascript:alert(1)', label: 'bad'},
            ]))"""
        )
        self.visit("/en/admin/")
        voices = self.section("Pinned").locator(".b-nav-list .b-nav-label")
        expect(voices).to_have_text(["<b>Tags</b>"])
        self.assertIsNone(page.evaluate("window.hacked"))
        expect(self.section("Pinned").locator("img")).to_have_count(0)

    def test_sections_of_the_menu_are_remembered(self):
        page = self.page
        system = page.locator("details.baton-menu-group[data-baton-section=system]")
        expect(system).to_have_attribute("open", "")
        system.locator(":scope > summary").click()
        expect(system).not_to_have_attribute("open", "")
        # remembered on the toggle event, which comes a moment after the click
        page.wait_for_function("JSON.parse(localStorage.getItem('baton-sections') || '{}').system === false")
        self.visit("/en/admin/")
        expect(system).not_to_have_attribute("open", "")
        # the section of the current page opens all the same
        self.visit("/en/admin/app/user/")
        expect(system).to_have_attribute("open", "")

    def test_sections_always_open(self):
        baton = {**settings.BATON, "MENU_SECTIONS_ALWAYS_OPEN": True}
        with override_settings(BATON=baton):
            self.visit("/en/admin/news/tag/")
            self.visit("/en/admin/")
            page = self.page
            expect(self.section("Recent").get_by_role("link", name="Tags")).to_be_visible()
            # their titles do not close them, nor show a chevron
            system = page.locator("details.baton-menu-group[data-baton-section=system]")
            expect(system.locator(".b-nav-chevron")).to_have_count(0)
            system.locator(":scope > summary").click()
            expect(system).to_have_attribute("open", "")
            expect(system.get_by_role("link", name="Users")).to_be_visible()
            # in the rail they open beside it like the others
            page.locator("[data-baton-sidebar-toggle]").click()
            expect(system.get_by_role("link", name="Users")).to_be_hidden()
            system.locator(":scope > summary").click()
            expect(system.get_by_role("link", name="Users")).to_be_visible()
            page.locator("[data-baton-sidebar-toggle]").click()
            expect(system).to_have_attribute("open", "")

    def test_the_pages_follow_the_language(self):
        # stored in English, as Baton stored them before the key: the url only
        self.page.evaluate(
            """() => {
                localStorage.setItem(`baton-pinned:${document.getElementById('baton-personal').dataset.batonUser}`, JSON.stringify([{url: '/en/admin/news/category/', label: 'Categories', detail: 'News', icon: ''}]))
                localStorage.setItem(`baton-recent:${document.getElementById('baton-personal').dataset.batonUser}`, JSON.stringify([{url: '/en/admin/news/news/1/change/', label: 'Glen Hansard', detail: 'Article', icon: ''}]))
                localStorage.setItem('baton-sections', JSON.stringify({pinned: true, recent: true}))
            }"""
        )
        self.visit("/it/admin/")
        sections = self.page.locator("#baton-personal .baton-menu-section")
        # a page of the menu: its current name; the links in the current language
        pinned = sections.nth(0).locator(".b-nav-item")
        expect(pinned).to_have_text("Categorie")
        expect(pinned).to_have_attribute("href", "/it/admin/news/category/")
        recent = sections.nth(1).locator(".b-nav-item")
        expect(recent).to_have_text("Glen Hansard")
        expect(recent).to_have_attribute("href", "/it/admin/news/news/1/change/")
        # the page itself is one entry, whatever the language it was visited in
        self.visit("/it/admin/news/news/1/change/")
        keys = self.page.evaluate("JSON.parse(localStorage.getItem(`baton-recent:${document.getElementById('baton-personal').dataset.batonUser}`)).map((page) => page.key)")
        self.assertEqual(keys.count("/admin/news/news/1/change/"), 1)

    def test_each_user_has_their_own_pages(self):
        from django.contrib.auth import get_user_model

        get_user_model().objects.create_superuser("other", "other@otto.to.it", "other")
        # the lists of the betas, one for the whole browser: whose they were is not known
        self.page.evaluate("localStorage.setItem('baton-recent', JSON.stringify([{url: '/en/admin/news/tag/', label: 'Tags', icon: ''}]))")
        self.visit("/en/admin/news/news/")
        self.visit("/en/admin/")
        self.assertIsNone(self.page.evaluate("localStorage.getItem('baton-recent')"))
        expect(self.section("Recent").locator(".b-nav-list .b-nav-label")).to_have_text(["Articles"])
        # another user on the same browser: not the pages of the first one
        self.page.goto(self.url("/en/admin/logout/"))
        self.page.context.clear_cookies()
        self.page.goto(self.url("/en/admin/"))
        self.page.fill("#id_username", "other")
        self.page.fill("#id_password", "other")
        self.page.click("input[type=submit]")
        self.wait_baton_ready()
        expect(self.section("Recent")).to_have_count(0)
        self.visit("/en/admin/news/tag/")
        self.visit("/en/admin/")
        expect(self.section("Recent").locator(".b-nav-list .b-nav-label")).to_have_text(["Tags"])

    def test_an_object_takes_the_icon_of_its_list(self):
        # stored with no icon (or an old one): the one of the list it belongs to
        self.page.evaluate(
            """() => {
                localStorage.setItem(`baton-recent:${document.getElementById('baton-personal').dataset.batonUser}`, JSON.stringify([{url: '/en/admin/baton/batontheme/1/change/', label: 'Violet', detail: 'Theme', icon: ''}]))
                localStorage.setItem('baton-sections', JSON.stringify({recent: true}))
            }"""
        )
        self.visit("/en/admin/")
        list_icon = self.page.evaluate(
            "JSON.parse(document.getElementById('baton-palette-data').textContent).items.find((item) => item.url.endsWith('/admin/baton/batontheme/')).icon"
        )
        recent = self.section("Recent").locator(".baton-personal-voice .b-nav-icon svg").first
        # the same drawing (the markup is serialized differently by the browser)
        paths = "(svg) => [...svg.querySelectorAll('path, circle')].map((e) => e.getAttribute('d') || e.getAttribute('cx'))"
        expected = self.page.evaluate(f"(html) => ({paths})(Object.assign(document.createElement('div'), {{innerHTML: html}}).firstChild)", list_icon)
        self.assertEqual(recent.evaluate(paths), expected)
