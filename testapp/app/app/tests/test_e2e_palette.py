from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonPalette(PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def setUp(self):
        super().setUp()
        self.login("/admin/news/news/")
        self.wait_baton_ready()

    def labels(self):
        return self.page.locator("#baton-palette .b-palette-item .b-palette-label")

    def test_open_and_go(self):
        page = self.page
        palette = page.locator("#baton-palette")
        expect(palette).to_be_hidden()
        page.keyboard.press("Control+k")
        expect(palette).to_be_visible()
        expect(page.locator("#baton-palette .b-palette-input")).to_be_focused()
        # without a query: the pages and the commands
        expect(page.locator("#baton-palette .b-palette-heading").first).to_be_visible()
        expect(self.labels().filter(has_text="Tags")).to_have_count(1)
        # a query with a typo still finds the page, first
        page.keyboard.type("tgs")
        expect(self.labels().first).to_have_text("Tags")
        page.keyboard.press("Enter")
        self.wait_baton_ready()
        self.assertTrue(page.url.endswith("/en/admin/news/tag/"))

    def test_the_header_field_opens_it(self):
        page = self.page
        page.click("[data-baton-open-palette]")
        expect(page.locator("#baton-palette")).to_be_visible()
        page.keyboard.press("Escape")
        expect(page.locator("#baton-palette")).to_be_hidden()

    def test_arrows_and_add_actions(self):
        page = self.page
        page.keyboard.press("Control+k")
        page.keyboard.type("add")
        active = page.locator('#baton-palette .b-palette-item[aria-selected="true"] .b-palette-label')
        expect(active).to_have_count(1)
        first = active.inner_text()
        self.assertTrue(first.startswith("Add "))
        page.keyboard.press("ArrowDown")
        expect(active).not_to_have_text(first)
        page.keyboard.press("ArrowUp")
        expect(active).to_have_text(first)
        page.keyboard.press("Enter")
        self.wait_baton_ready()
        self.assertTrue(page.url.endswith("/add/"))

    def test_search_field_results_are_text(self):
        page = self.page
        page.keyboard.press("Control+k")
        page.keyboard.type("glen")
        # SEARCH_FIELD of the testapp: its results, as text
        result = page.locator("#baton-palette .b-palette-item", has_text="Glen Hansard edit")
        expect(result).to_be_visible()
        expect(result.locator(".b-palette-detail")).to_have_text("Search news")

    def test_slash_where_there_is_no_search(self):
        page = self.page
        # a changelist: "/" is the search of the list
        page.keyboard.press("/")
        expect(page.locator("#searchbar")).to_be_focused()
        expect(page.locator("#baton-palette")).to_be_hidden()
        # elsewhere it opens the palette
        page.goto(self.url("/en/admin/"))
        self.wait_baton_ready()
        page.keyboard.press("/")
        expect(page.locator("#baton-palette")).to_be_visible()

    def test_commands(self):
        page = self.page
        page.keyboard.press("Control+k")
        page.keyboard.type("dark theme")
        page.keyboard.press("Enter")
        expect(page.locator("html")).to_have_attribute("data-theme", "dark")

    def test_a_project_registers_its_items(self):
        page = self.page
        page.evaluate("Baton.palette.register({ label: 'Reindex the search', action: () => { window.reindexed = true } })")
        page.keyboard.press("Control+k")
        page.keyboard.type("reindex")
        page.keyboard.press("Enter")
        self.assertTrue(page.evaluate("window.reindexed"))

    def test_keyboard_shortcuts(self):
        page = self.page
        dialog = page.locator("dialog.baton-modal[open]")
        # "?" opens them, not while typing in a field
        page.locator("#searchbar").focus()
        page.keyboard.press("Shift+?")
        expect(dialog).to_have_count(0)
        page.locator("#searchbar").blur()
        page.keyboard.press("Shift+?")
        expect(dialog.locator(".baton-modal-title")).to_have_text("Keyboard shortcuts")
        expect(dialog.locator(".baton-shortcuts section")).to_have_count(3)
        page.keyboard.press("Escape")
        expect(dialog).to_have_count(0)
        # a command of the palette too
        page.keyboard.press("Control+k")
        page.keyboard.type("shortcuts")
        page.keyboard.press("Enter")
        expect(dialog.locator(".baton-modal-title")).to_have_text("Keyboard shortcuts")
