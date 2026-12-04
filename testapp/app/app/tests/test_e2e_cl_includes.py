from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonClIncludes(PlaywrightTestCase):
    def setUp(self):
        super().setUp()
        self.login("/admin/news/news/")
        self.wait_baton_ready()

    def test_includes(self):
        page = self.page
        include = page.locator(".baton-cl-include-above")
        expect(include).to_be_visible()

        # the element right after the include should be the changelist form
        sibling = include.locator("xpath=following-sibling::*[1]")
        self.assertEqual(sibling.get_attribute("id"), "changelist-form")

    def test_an_empty_list_filled_by_a_script(self):
        # django-cabinet lists its folders where Django renders no results: the
        # empty state of Baton gives way to the table the script adds
        page = self.page
        page.goto(f"{self.live_server_url}/admin/news/news/?q=no-such-news-at-all")
        self.wait_baton_ready()
        empty = page.locator(".changelist-empty")
        expect(empty).to_be_visible()
        page.evaluate(
            """() => document.querySelector('.changelist-empty')
                .insertAdjacentHTML('afterend', '<div class="results"><table id="result_list"></table></div>')"""
        )
        expect(empty).to_be_hidden()
