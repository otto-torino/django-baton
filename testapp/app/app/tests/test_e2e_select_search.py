"""The selects with many options get a search (SELECT_SEARCH_THRESHOLD), in the panel of the switches."""

import re

from django.conf import settings
from django.test import override_settings
from playwright.sync_api import expect

from .utils import PlaywrightTestCase

PREFIX = "news-activity-content_type-object_id"


@override_settings(BATON={**settings.BATON, "SELECT_SEARCH_THRESHOLD": 2})
class TestBatonSelectSearch(PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def setUp(self):
        super().setUp()
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        self.page.locator(".b-underline-nav .b-tab", has_text="Activities").click()

    def field(self, index, name):
        return self.page.locator(f"#id_{PREFIX}-{index}-{name} + button.b-select-search")

    @property
    def panel(self):
        return self.page.locator(".b-select-search-panel:popover-open")

    def test_a_long_select_gets_a_search_and_stays_the_value_of_the_form(self):
        select = self.page.locator(f"#id_{PREFIX}-0-user")
        field = self.field(0, "user")
        expect(field).to_have_text("admin")
        expect(select).to_have_attribute("aria-hidden", "true")
        # named by the label, then the value
        expect(field).to_have_accessible_name(re.compile(r"^User\W*admin$", re.IGNORECASE))

        field.click()
        expect(field).to_have_attribute("aria-expanded", "true")
        search = self.panel.get_by_role("searchbox")
        expect(search).to_be_focused()
        items = self.panel.locator(".baton-switcher-list button")
        expect(items).to_have_count(4)  # the empty one and the 3 users
        expect(self.panel.locator("[aria-current]")).to_have_text("admin")

        search.fill("cir")
        expect(items).to_have_count(1)
        self.page.keyboard.press("Enter")
        expect(self.panel).to_have_count(0)
        expect(field).to_have_text("ciro")
        expect(field).to_be_focused()
        self.assertEqual(select.evaluate("s => s.selectedOptions[0].text"), "ciro")

    def test_escape_keeps_the_choice(self):
        field = self.field(0, "user")
        field.click()
        self.panel.get_by_role("searchbox").fill("nobody")
        expect(self.panel.locator("p:visible")).to_have_text("No results")
        self.page.keyboard.press("Escape")
        expect(self.panel).to_have_count(0)
        expect(field).to_have_text("admin")

    def test_the_keys_of_a_select_on_the_closed_field(self):
        field = self.field(0, "user")
        field.focus()
        # a letter starts the search
        self.page.keyboard.press("c")
        expect(self.panel.get_by_role("searchbox")).to_have_value("c")
        self.page.keyboard.press("ArrowDown")
        self.page.keyboard.press("Enter")
        expect(field).to_have_text("ciro")

    def test_the_panel_stays_inside_the_window_and_off_the_field(self):
        field = self.field(0, "activity_type")
        field.click()
        expect(self.panel).to_be_visible()
        box = self.panel.bounding_box()
        anchor = field.bounding_box()
        self.assertGreaterEqual(box["y"], 0)
        self.assertLessEqual(box["y"] + box["height"], self.viewport["height"])
        overlaps = box["y"] < anchor["y"] + anchor["height"] and anchor["y"] < box["y"] + box["height"]
        self.assertFalse(overlaps)

    def test_a_script_that_changes_the_select_is_followed(self):
        select = self.page.locator(f"#id_{PREFIX}-0-user")
        select.evaluate(
            "s => { s.add(new Option('newcomer', '999', true, true)); s.dispatchEvent(new Event('change', { bubbles: true })) }"
        )
        expect(self.field(0, "user")).to_have_text("newcomer")

    def test_new_inline_rows_get_it_and_the_template_row_does_not(self):
        self.page.locator(f"#{PREFIX}-group .add-row a").click()
        expect(self.field(2, "user")).to_be_visible()
        expect(self.page.locator(f"#id_{PREFIX}-__prefix__-user + .b-select-search")).to_have_count(0)

    def test_the_autocomplete_fields_of_django_stay_as_they_are(self):
        # category is in autocomplete_fields: select2, not Baton's search
        expect(self.page.locator("#id_category + .b-select-search")).to_have_count(0)


@override_settings(BATON={**settings.BATON, "SELECT_SEARCH_THRESHOLD": 0})
class TestBatonSelectSearchOff(PlaywrightTestCase):
    def test_zero_keeps_the_native_selects(self):
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        expect(self.page.locator(f"#id_{PREFIX}-0-user")).to_be_attached()
        self.assertEqual(self.page.locator(".b-select-search").count(), 0)
