from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonChangelistActions(PlaywrightTestCase):
    """The bar of the bulk actions, shown while rows are selected."""

    viewport = {"width": 1280, "height": 720}

    def setUp(self):
        super().setUp()
        self.login("/admin/news/news/")
        self.wait_baton_ready()

    def test_the_bar_follows_the_selection(self):
        page = self.page
        bar = page.locator(".baton-actions-bar")
        expect(bar).not_to_have_attribute("data-active", "")
        page.locator("#result_list tbody input.action-select").first.check()
        expect(bar).to_have_attribute("data-active", "")
        # on one line, centred on the content (the window without the sidebar)
        box = bar.bounding_box()
        self.assertLess(box["height"], 60)
        content = page.locator("#content-start").bounding_box()
        self.assertAlmostEqual(box["x"] + box["width"] / 2, content["x"] + (1280 - content["x"]) / 2, delta=2)
        # the select leaves room to its arrow
        select = bar.locator("select")
        self.assertEqual(select.evaluate("e => getComputedStyle(e).paddingInlineEnd"), "32px")
        # deselect all: the bar goes
        page.locator("#result_list tbody input.action-select").first.uncheck()
        expect(bar).not_to_have_attribute("data-active", "")
