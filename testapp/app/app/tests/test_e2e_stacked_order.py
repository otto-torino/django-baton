from playwright.sync_api import expect

from news.models import Video

from .utils import PlaywrightTestCase


class TestBatonStackedOrder(PlaywrightTestCase):
    """A stacked inline ordered by a position field (VideosInline)."""

    viewport = {"width": 1400, "height": 1000}

    def setUp(self):
        super().setUp()
        Video.objects.filter(news_id=1).update(position=0)
        Video.objects.create(news_id=1, code="second", caption="Second video", position=1)
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        self.page.locator(".b-underline-nav .b-tab", has_text="Videos").click()

    def codes(self):
        return list(Video.objects.filter(news_id=1).order_by("position").values_list("code", flat=True))

    def rows(self):
        return self.page.locator("#videos-group .baton-stacked-row.has_original")

    def test_the_position_is_set_by_the_handle(self):
        page = self.page
        rows = self.rows()
        expect(rows).to_have_count(2)
        # a handle in the header of every row, the field of the position hidden
        expect(rows.first.locator(".baton-inline-handle")).to_be_visible()
        expect(page.locator("[name='videos-0-position']")).to_be_hidden()
        first = self.codes()[0]
        # the arrows on the handle move the row
        rows.first.locator(".baton-inline-handle").focus()
        page.keyboard.press("ArrowDown")
        expect(rows.last.locator("[name$='-code']")).to_have_value(first)
        page.locator("input[name=_continue]").first.click()
        self.wait_baton_ready()
        self.assertEqual(self.codes(), ["second", first])

    def test_the_menu_moves_the_row(self):
        page = self.page
        rows = self.rows()
        first = self.codes()[0]
        rows.last.locator(".baton-inline-menu").click()
        page.get_by_role("menuitem", name="Move up").click()
        expect(rows.first.locator("[name$='-code']")).to_have_value("second")
        page.locator("input[name=_continue]").first.click()
        self.wait_baton_ready()
        self.assertEqual(self.codes(), ["second", first])
