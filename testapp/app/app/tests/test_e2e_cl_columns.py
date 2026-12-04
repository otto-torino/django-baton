from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonClColumns(PlaywrightTestCase):
    def setUp(self):
        super().setUp()
        self.login("/admin/news/news/")
        self.wait_baton_ready()

    def open_columns(self):
        self.page.locator(".changelist-columns-toggler").click()
        expect(self.page.locator(".columns-toggle-list")).to_be_visible()

    def test_hidden_by_default(self):
        page = self.page
        # datetime is in baton_cl_hidden_columns, date is not
        expect(page.locator("#result_list th.column-datetime")).to_be_hidden()
        expect(page.locator("#result_list td.field-datetime").first).to_be_hidden()
        expect(page.locator("#result_list th.column-date")).to_be_visible()

        self.open_columns()
        expect(page.locator("#column-toggle-datetime")).not_to_be_checked()
        expect(page.locator("#column-toggle-date")).to_be_checked()

    def test_choices_win_over_the_default(self):
        page = self.page
        self.open_columns()
        page.locator("#column-toggle-datetime").check()
        page.locator("#column-toggle-date").uncheck()
        expect(page.locator("#result_list th.column-datetime")).to_be_visible()
        expect(page.locator("#result_list th.column-date")).to_be_hidden()

        page.reload()
        self.wait_baton_ready()
        expect(page.locator("#result_list th.column-datetime")).to_be_visible()
        expect(page.locator("#result_list th.column-date")).to_be_hidden()

    def test_old_storage_format(self):
        page = self.page
        # the list of the hidden columns, as stored before the default hidden columns
        page.evaluate("localStorage.setItem('baton-hidden-columns:' + location.pathname, '[\"date\"]')")
        page.reload()
        self.wait_baton_ready()
        expect(page.locator("#result_list th.column-date")).to_be_hidden()
        expect(page.locator("#result_list th.column-datetime")).to_be_hidden()


class TestBatonClStickyHeader(PlaywrightTestCase):
    """The header of the columns stays under the header of the page while the list scrolls."""

    viewport = {"width": 1400, "height": 300}

    def setUp(self):
        super().setUp()
        self.login("/admin/news/news/")
        self.wait_baton_ready()

    def test_sticky_when_the_table_fits(self):
        page = self.page
        box = page.locator(".results")
        expect(box).to_have_attribute("data-baton-sticky", "")
        self.assertEqual(box.evaluate("box => getComputedStyle(box).overflowX"), "visible")
        # the rows of the fixture are few: taller ones, to scroll inside the table
        page.locator("#result_list").evaluate("table => table.querySelectorAll('tbody td').forEach((td) => { td.style.height = '400px' })")
        header = page.locator("#result_list thead th").first
        top = header.bounding_box()["y"]
        page.evaluate("window.scrollTo(0, 400)")
        page.wait_for_function("window.scrollY > 300")
        # under the header of the page (4rem), no longer where it was
        self.assertGreater(top, 64)
        self.assertAlmostEqual(header.bounding_box()["y"], 64, delta=1)

    def test_not_when_the_table_is_wider(self):
        page = self.page
        box = page.locator(".results")
        expect(box).to_have_attribute("data-baton-sticky", "")
        # a table wider than its box: it scrolls sideways, without the sticky header
        page.locator("#result_list").evaluate("table => { table.style.minWidth = '3000px' }")
        expect(box).not_to_have_attribute("data-baton-sticky", "")
        self.assertEqual(box.evaluate("box => getComputedStyle(box).overflowX"), "auto")


class TestBatonClNowrap(PlaywrightTestCase):
    """Django's nowrap class (a date, a time, a foreign key): its cell on one line."""

    viewport = {"width": 700, "height": 900}

    def test_a_date_on_one_line(self):
        self.login("/admin/news/news/")
        self.wait_baton_ready()
        cell = self.page.locator("#result_list tbody tr").first.locator("td.field-date")
        expect(cell).to_have_class("field-date nowrap")
        self.assertEqual(cell.evaluate("e => getComputedStyle(e).whiteSpace"), "nowrap")
