from django.test import override_settings
from playwright.sync_api import expect

from .utils import PlaywrightTestCase, app_menu

APP_MENU = app_menu()


class TestBatonMenu(PlaywrightTestCase):
    def setUp(self):
        super().setUp()
        self.login()
        self.wait_baton_ready()

    def section(self, label):
        return self.page.locator(".baton-menu-section").filter(
            has=self.page.locator(".b-nav-heading", has_text=label)
        )

    def test_sections(self):
        page = self.page
        expect(page.locator("#baton-sidebar")).to_be_visible()
        expect(page.locator("#baton-menu .b-nav-heading")).to_have_text(["System", "News", "Tools"])
        # every voice of the first level has an icon
        for item in page.locator("#baton-menu .b-nav-list > li > a, #baton-menu .b-nav-list > li > details > summary").all():
            expect(item.locator(".b-nav-icon svg")).to_have_count(1)

    def test_the_icon_of_a_title_stands_for_its_voices(self):
        page = self.page
        news = self.section("News")
        # the title has an icon of its own: its voices show none
        expect(news.locator("summary .b-nav-icon")).to_be_visible()
        expect(news.get_by_role("link", name="Articles").locator(".b-nav-icon")).to_be_hidden()
        # in the rail its flyout shows them
        page.locator("[data-baton-sidebar-toggle]").click()
        news.locator("summary").click()
        expect(news.get_by_role("link", name="Articles").locator(".b-nav-icon")).to_be_visible()

    @override_settings(BATON=APP_MENU)
    def test_a_title_without_icon(self):
        page = self.page
        page.goto(self.url("/en/admin/"))
        self.wait_baton_ready()
        system = self.section("System")
        auth = page.locator("details.baton-menu-branch", has=page.locator("summary", has_text="Authentication"))
        # no icon of its own: its voices keep theirs, the children of a voice none
        expect(system.locator(":scope details.baton-menu-group > summary .b-nav-icon")).to_be_hidden()
        expect(auth.locator(":scope > summary .b-nav-icon")).to_be_visible()
        if not auth.evaluate("details => details.open"):
            auth.locator(":scope > summary").click()
        expect(auth.locator("a", has_text="Groups")).to_be_visible()
        expect(auth.locator("a", has_text="Groups").locator(".b-nav-icon")).to_be_hidden()
        # in the rail the title is a folder
        page.locator("[data-baton-sidebar-toggle]").click()
        expect(system.locator(":scope details.baton-menu-group > summary .b-nav-icon")).to_be_visible()

    @override_settings(BATON=APP_MENU)
    def test_an_app_opens_its_models(self):
        page = self.page
        # a menu with an app voice (the testapp has none)
        page.goto(self.url("/en/admin/"))
        self.wait_baton_ready()
        auth = page.locator("details.baton-menu-branch", has=page.locator("summary", has_text="Authentication"))
        # hidden while closed: by text, roles skip hidden elements
        groups = auth.locator("a", has_text="Groups")
        expect(groups).to_be_hidden()
        self.assertTrue(groups.get_attribute("href").endswith("/en/admin/auth/group/"))
        auth.locator("summary").click()
        expect(groups).to_be_visible()

    def test_titles_with_voices(self):
        page = self.page
        # News is default_open
        news = self.section("News")
        expect(news.locator("details.baton-menu-group")).to_have_attribute("open", "")
        expect(news.locator(".b-nav-item")).to_have_text(["Categories", "Articles", "Tags"])
        self.assertTrue(news.get_by_role("link", name="Categories").get_attribute("href").endswith("/admin/news/category/"))
        self.assertTrue(news.get_by_role("link", name="Articles").get_attribute("href").endswith("/en/admin/news/news/"))
        # Tools is not: its voices show when it opens
        tools = self.section("Tools")
        password = tools.locator("a", has_text="Password generator")
        expect(password).to_be_hidden()
        tools.locator("summary").click()
        expect(password).to_be_visible()
        # an external voice opens in a new tab
        expect(tools.get_by_role("link", name="Google search")).to_have_attribute("target", "_blank")

    def test_the_voice_of_the_current_page(self):
        page = self.page
        page.goto(self.url("/en/admin/news/news/"))
        self.wait_baton_ready()
        current = page.locator('#baton-menu [aria-current="page"]')
        expect(current).to_have_count(1)
        expect(current).to_have_text("Articles")
        # a voice in a section: the section opens on it
        page.goto(self.url("/en/admin/auth/group/"))
        self.wait_baton_ready()
        current = page.locator('#baton-menu [aria-current="page"]')
        expect(current).to_have_text("Groups")
        expect(current).to_be_visible()
        # a free voice active by its regex
        page.goto(self.url("/en/admin/news/category/"))
        self.wait_baton_ready()
        expect(page.locator('#baton-menu [aria-current="page"]')).to_have_text("Categories")
