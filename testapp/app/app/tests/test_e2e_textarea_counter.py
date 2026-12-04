"""The count of words and characters under the textareas of the change form."""

import re

from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonTextareaCounter(PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def setUp(self):
        super().setUp()
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        self.page.locator(".b-underline-nav .b-tab", has_text="Attachments").click()

    def test_the_counter_follows_the_text(self):
        textarea = self.page.locator("#id_attachments_summary_en")
        counter = self.page.locator("#id_attachments_summary_en_baton_counter")
        expect(counter).to_have_text("0 words · 0 characters")
        textarea.fill("Baton counts — these words 🙂")
        expect(counter).to_have_text("4 words · 28 characters")
        textarea.fill("one")
        expect(counter).to_have_text("1 word · 3 characters")

    def test_the_row_of_the_counter_is_as_wide_as_its_textarea(self):
        textarea = self.page.locator("#id_attachments_summary_en")
        footer = self.page.locator("#id_attachments_summary_en_baton_footer")
        expect(footer).to_be_visible()
        # the ResizeObserver sets the width asynchronously once the tab shows the
        # textarea: on a busy machine the row can be measured before that
        expect(footer).to_have_attribute("style", re.compile(r"\bwidth:"))
        self.assertEqual(
            round(footer.bounding_box()["width"]), round(textarea.bounding_box()["width"])
        )

    def test_rich_text_editors_have_no_counter_of_baton(self):
        # the hidden textarea of django-editor-js
        expect(self.page.locator("#id_body_en_baton_counter")).to_have_count(0)

    def test_a_new_inline_row_counts_too(self):
        group = self.page.locator("#attachments-group")
        rows = group.locator(".dynamic-attachments")
        count = rows.count()
        group.locator(".add-row a").click()
        expect(rows).to_have_count(count + 1)
        textarea = rows.nth(count).locator("textarea").first
        counter = self.page.locator(f"#{textarea.get_attribute('id')}_baton_counter")
        textarea.fill("two words")
        expect(counter).to_have_text("2 words · 9 characters")

    def test_a_textarea_replaced_by_a_widget_has_no_counter(self):
        # a map, an editor…: the hidden attribute, a class, aria-hidden; not a closed tab
        self.page.evaluate("""() => {
            const row = document.createElement('div')
            row.innerHTML = '<textarea id="by-attribute" hidden></textarea>' +
              '<style>.replaced { display: none }</style><textarea id="by-class" class="replaced"></textarea>' +
              '<textarea id="by-aria" aria-hidden="true"></textarea>' +
              '<div hidden><textarea id="in-a-closed-tab"></textarea></div>'
            document.querySelector('#news_form').append(row)
            row.dispatchEvent(new Event('formset:added', { bubbles: true }))
        }""")
        expect(self.page.locator("#in-a-closed-tab_baton_counter")).to_have_count(1)
        for name in ("by-attribute", "by-class", "by-aria"):
            expect(self.page.locator(f"#{name}_baton_counter")).to_have_count(0)
