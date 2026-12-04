"""The versions of a field in several languages share a row: side by side in
the width there is, or all one under the other when a column would be too
narrow. And the textareas: as wide as the fields, widened by the user."""

from playwright.sync_api import expect

from .utils import PlaywrightTestCase

BOXES = """(selector) => [...document.querySelectorAll(selector)].map((element) => {
  const box = element.getBoundingClientRect()
  return { x: Math.round(box.x), y: Math.round(box.y), width: Math.round(box.width) }
})"""


class TranslatedFieldsMixin:
    def open(self):
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()

    def columns(self, field):
        """The boxes of the versions of a field (its rows), in their order."""
        return self.page.evaluate(BOXES, f".b-translated-row > .field-{field}_en, .b-translated-row > .field-{field}_it")


class TestTranslatedFieldsWide(TranslatedFieldsMixin, PlaywrightTestCase):
    viewport = {"width": 1920, "height": 1000}

    def test_the_form_takes_the_room_and_the_languages_are_side_by_side(self):
        self.open()
        # wider than the readable width of a form without translations (64rem)
        width = self.page.locator("#content-main").evaluate("e => e.getBoundingClientRect().width")
        self.assertGreater(width, 1024)
        first, second = self.columns("title")
        self.assertEqual(first["y"], second["y"])
        self.assertLess(first["x"], second["x"])


class TestTranslatedFieldsNarrow(TranslatedFieldsMixin, PlaywrightTestCase):
    viewport = {"width": 800, "height": 1000}

    def test_the_languages_of_a_text_go_one_under_the_other(self):
        self.open()
        self.page.locator(".b-underline-nav .b-tab", has_text="Attachments").click()
        # a line: still side by side
        first, second = self.columns("title")
        self.assertEqual(first["y"], second["y"])
        # a textarea: all of them below each other, the whole row each
        first, second = self.columns("attachments_summary")
        self.assertEqual(first["x"], second["x"])
        self.assertGreater(second["y"], first["y"])
        self.assertEqual(first["width"], second["width"])


class TestTextareaWidth(PlaywrightTestCase):
    viewport = {"width": 1400, "height": 1000}

    def test_a_textarea_is_widened_and_its_footer_follows(self):
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        self.page.locator(".b-underline-nav .b-tab", has_text="Attachments").click()
        textarea = self.page.locator("#id_attachments_summary_en")
        footer = self.page.locator("#id_attachments_summary_en_baton_footer")
        expect(footer).to_be_visible()
        self.assertEqual(textarea.evaluate("e => getComputedStyle(e).resize"), "both")
        column = textarea.evaluate("e => e.parentElement.getBoundingClientRect().width")
        # as the user drags the corner: narrower, then wider than the row (it stops there)
        textarea.evaluate("e => { e.style.width = '300px' }")
        self.assertEqual(round(textarea.bounding_box()["width"]), 300)
        expect(footer).to_have_attribute("style", "max-width: 300px;")
        textarea.evaluate("e => { e.style.width = '5000px' }")
        self.assertLessEqual(round(textarea.bounding_box()["width"]), round(column))
