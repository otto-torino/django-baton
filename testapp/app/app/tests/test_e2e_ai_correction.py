"""The AI corrections: a button on the right of the field, as the object tools."""

from django.conf import settings
from django.test import override_settings
from playwright.sync_api import expect

from .utils import FakeAICatalogMixin, PlaywrightTestCase, TEST_AI_MODELS


# the buttons show up only with the credentials, which the CI does not have: none of these tests reaches the API
# fake credentials: a made-up catalog of the service (FakeAICatalogMixin), no request to it
@override_settings(BATON={**settings.BATON, "BATON_CLIENT_ID": "e2e", "BATON_CLIENT_SECRET": "e2e",
                         "AI": {**settings.BATON["AI"], **TEST_AI_MODELS}})
class TestBatonAiCorrection(FakeAICatalogMixin, PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def assert_on_the_right(self, field, button):
        # both read at once: the editors above grow when they load, and move the page between two reads
        field_box, button_box = field.evaluate(
            "(field, button) => [field, button].map((el) => el.getBoundingClientRect().toJSON())",
            button.element_handle(),
        )
        self.assertGreaterEqual(button_box["x"], field_box["x"] + field_box["width"])
        self.assertEqual(round(button_box["y"]), round(field_box["y"]))

    def test_the_button_sits_on_the_right_of_a_text_input(self):
        self.login("/admin/news/news/2/change/")
        self.wait_baton_ready()
        button = self.page.locator("#id_title_en + a.baton-correction-button")
        expect(button).to_have_count(1)
        expect(button).to_have_class("btn btn-primary baton-correction-button")
        expect(button).to_have_attribute("title", "Correct the text")
        expect(self.page.locator('label[for="id_title_en"] a[data-baton-button]')).to_have_count(0)
        self.assert_on_the_right(self.page.locator("#id_title_en"), button)

    def test_the_button_sits_on_the_right_of_an_editor(self):
        self.login("/admin/news/news/2/change/")
        self.wait_baton_ready()
        button = self.page.locator("#id_body_summary_wrapper + a.baton-correction-button")
        expect(button).to_have_count(1)
        self.assert_on_the_right(self.page.locator("#id_body_summary_wrapper"), button)

    def test_no_button_on_the_time_of_a_datetime(self):
        self.login("/admin/news/news/2/change/")
        self.wait_baton_ready()
        expect(self.page.locator("#id_datetime_0 ~ a.baton-correction-button")).to_have_count(0)
        expect(self.page.locator("#id_datetime_1 ~ a.baton-correction-button")).to_have_count(0)

    def test_the_button_of_an_added_inline_row_corrects_its_field(self):
        self.login("/admin/news/news/2/change/")
        self.wait_baton_ready()
        requests = []

        def answer(route):
            requests.append(route.request.post_data_json)
            route.fulfill(json={"data": {"text": requests[-1]["text"]}})

        self.page.route("**/correct/", answer)
        self.page.get_by_role("tab", name="Videos").first.click()
        before = self.page.locator('[id^="id_videos-"][id$="-caption"]:not([id*="__prefix__"])').count()
        self.page.locator("#videos-group .add-row a").click()
        caption = self.page.locator(f"#id_videos-{before}-caption")
        caption.fill("A new caption")
        button = self.page.locator(f"#id_videos-{before}-caption + a.baton-correction-button")
        button.click()
        # the text is already correct: the check comes after the button of the new row
        expect(button.locator("+ .baton-correction-ok")).to_have_count(1)
        self.assertEqual([(r["id"], r["text"]) for r in requests], [(f"id_videos-{before}-caption", "A new caption")])
