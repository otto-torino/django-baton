from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonInputFilter(PlaywrightTestCase):
    def setUp(self):
        super().setUp()
        self.login("/admin/news/news/")
        self.wait_baton_ready()

    def test_filter(self):
        page = self.page
        expect(page.locator("#result_list tbody tr")).to_have_count(2)
        page.click(".changelist-filter-toggler")
        drawer = page.locator("#changelist-filter")
        expect(drawer).to_be_visible()
        drawer.locator(".baton-filter input[type=text]").first.fill("glen")
        drawer.locator(".baton-filter input[type=text]").first.press("Enter")
        self.wait_baton_ready()
        expect(page.locator("#result_list tbody tr")).to_have_count(1)
        # the active filter shows as a chip that removes it
        chip = page.locator(".changelist-active-filters .b-chip")
        expect(chip).to_contain_text("glen")
        # the drawer opens again after the navigation, to go on filtering
        expect(drawer).to_be_visible()
        page.keyboard.press("Escape")
        chip.click()
        self.wait_baton_ready()
        expect(page.locator("#result_list tbody tr")).to_have_count(2)
