import re

from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonDates(PlaywrightTestCase):
    """Django's date and time widgets, restyled: shortcuts, calendar, clock."""

    viewport = {"width": 1280, "height": 900}

    def setUp(self):
        super().setUp()
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        self.page.locator(".b-underline-nav .b-tab", has_text="Dates").click()

    def test_the_shortcuts_are_on_the_line_of_the_field(self):
        page = self.page
        field = page.locator("#id_date").bounding_box()
        today = page.locator(".field-date .datetimeshortcuts a").bounding_box()
        calendar = page.locator("#calendarlink0").bounding_box()
        # beside the field, vertically centred on it
        for box in (today, calendar):
            self.assertGreater(box["x"], field["x"] + field["width"])
            self.assertAlmostEqual(box["y"] + box["height"] / 2, field["y"] + field["height"] / 2, delta=2)
        # the icon is Baton's, not Django's sprite
        icon = page.locator("#calendarlink0 .date-icon")
        self.assertEqual(icon.evaluate("e => getComputedStyle(e).backgroundImage"), "none")

    def test_today_and_the_calendar_fill_the_field(self):
        page = self.page
        page.locator("#id_date").fill("")
        page.locator(".field-date .datetimeshortcuts a").click()
        expect(page.locator("#id_date")).not_to_have_value("")
        page.locator("#id_date").fill("")
        page.locator("#calendarlink0").click()
        box = page.locator("#calendarbox0")
        expect(box).to_be_visible()
        box.locator("td:not(.nonday) a", has_text="15").first.click()
        expect(box).to_be_hidden()
        # the 15th of the month shown, in the format of the language (15/03/2022, 2022-03-15…)
        expect(page.locator("#id_date")).to_have_value(re.compile(r"(^15\D|\D15$)"))
