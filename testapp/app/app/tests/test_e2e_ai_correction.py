"""The AI corrections: a button on the right of the field, as the tools at the top of the page."""

from django.conf import settings
from django.test import override_settings
from playwright.sync_api import expect

from .test_e2e_ai_tools import answer
from .utils import FakeAICatalogMixin, PlaywrightTestCase, TEST_AI_MODELS


# fake credentials: a made-up catalog of the service (FakeAICatalogMixin), no request to it
@override_settings(BATON={**settings.BATON, "BATON_CLIENT_ID": "e2e", "BATON_CLIENT_SECRET": "e2e",
                         "AI": {**settings.BATON["AI"], **TEST_AI_MODELS}})
class TestBatonAiCorrection(FakeAICatalogMixin, PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def setUp(self):
        super().setUp()
        self.login("/admin/news/news/2/change/")
        self.wait_baton_ready()

    def assert_on_the_right(self, field, button):
        # both read at once: the editors above grow when they load, and move the page between two reads
        field_box, button_box = field.evaluate(
            "(field, button) => [field, button].map((el) => el.getBoundingClientRect().toJSON())",
            button.element_handle(),
        )
        self.assertGreaterEqual(button_box["x"], field_box["x"] + field_box["width"])
        self.assertEqual(round(button_box["y"]), round(field_box["y"]))

    def test_the_button_sits_on_the_right_of_a_text_input(self):
        button = self.page.locator("#id_title_en + button.baton-ai-correct")
        expect(button).to_have_count(1)
        # as the tools at the top of the page, the height of the field
        expect(button).to_have_class("b-btn b-btn-icon baton-ai-correct baton-ai-button")
        expect(button).to_have_attribute("aria-label", "Check spelling (or Ctrl/Cmd + click on the field)")
        expect(self.page.locator('label[for="id_title_en"] ~ button')).to_have_count(0)
        self.assert_on_the_right(self.page.locator("#id_title_en"), button)
        self.assertEqual(button.bounding_box()["height"], self.page.locator("#id_title_en").bounding_box()["height"])

    def test_the_button_sits_on_the_right_of_an_editor(self):
        button = self.page.locator("#id_body_summary_wrapper + button.baton-ai-correct")
        expect(button).to_have_count(1)
        self.assert_on_the_right(self.page.locator("#id_body_summary_wrapper"), button)

    def test_the_counter_of_a_textarea_stays_under_it(self):
        self.page.get_by_role("tab", name="Videos").first.click()
        textarea = self.page.locator("#id_videos_summary_en")
        # the counter may come before the button in the page: it shows under both
        self.assert_on_the_right(textarea, self.page.locator("#id_videos_summary_en ~ button.baton-ai-correct"))
        counter_box, textarea_box = self.page.locator("#id_videos_summary_en_baton_counter").evaluate(
            "(counter, textarea) => [counter, textarea].map((el) => el.getBoundingClientRect().toJSON())",
            textarea.element_handle(),
        )
        self.assertGreater(counter_box["y"], textarea_box["y"] + textarea_box["height"])

    def test_a_correct_text_gets_a_check_after_the_button(self):
        page = self.page
        answer(page, "correct", {"text": page.locator("#id_title_en").input_value()})
        page.locator("#id_title_en + button.baton-ai-correct").click()
        expect(page.locator("#correct-id_title_en + #id_title_en_baton_correct")).to_be_visible()

    def test_the_button_of_an_added_inline_row_corrects_its_field(self):
        page = self.page
        requests = []
        answer(page, "correct", {"text": "A new caption"}, requests)
        page.get_by_role("tab", name="Videos").first.click()
        before = page.locator('[id^="id_videos-"][id$="-caption"]:not([id*="__prefix__"])').count()
        page.get_by_role("button", name="Add another Video").click()
        page.locator(f"#id_videos-{before}-caption").fill("A new caption")
        button = page.locator(f"#id_videos-{before}-caption + button.baton-ai-correct")
        button.click()
        expect(page.locator(f"#id_videos-{before}-caption_baton_correct")).to_be_visible()
        self.assertEqual([(r["id"], r["text"]) for r in requests], [(f"id_videos-{before}-caption", "A new caption")])
