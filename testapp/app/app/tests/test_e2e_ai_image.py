"""The AI image input, activated by the ai-image controller instead of inline scripts."""

import base64
import json

from django.conf import settings
from django.test import override_settings
from playwright.sync_api import expect

from .utils import FakeAICatalogMixin, PlaywrightTestCase, TEST_AI_MODELS


# the buttons need the credentials of Baton AI (never used: the requests are routed)
# fake credentials: a made-up catalog of the service (FakeAICatalogMixin), no request to it
CREDENTIALS = {"BATON_CLIENT_ID": "e2e", "BATON_CLIENT_SECRET": "e2e", "AI": {**settings.BATON["AI"], **TEST_AI_MODELS}}


@override_settings(BATON={**settings.BATON, **CREDENTIALS})
class TestBatonAiImageInput(FakeAICatalogMixin, PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def setUp(self):
        super().setUp()
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()

    def test_every_input_gets_its_buttons_without_inline_scripts(self):
        page = self.page
        inputs = page.locator("input[data-baton-ai-image]")
        self.assertGreater(inputs.count(), 1)
        for i in range(inputs.count()):
            name = inputs.nth(i).get_attribute("name")
            expect(page.locator(f'[id="generate-image-{name}"]')).to_have_count(1)
        expect(page.locator("#vision-button-id_image")).to_have_count(1)
        self.assertEqual(page.locator(".field-image script").count(), 0)

    def test_clicking_the_preview_moves_the_subject(self):
        page = self.page
        subject = page.locator("#id_image_subject_location")
        self.assertEqual(subject.input_value(), "50,50")

        # the pin replaces the field
        expect(page.locator(".form-row:has(> .b-field #id_image_subject_location)")).to_be_hidden()

        preview = self.show_image_field()
        pin = preview.locator(".baton-subject-pin")
        expect(pin).to_be_visible()
        self.assertEqual(pin.get_attribute("aria-valuetext"), "50%, 50%")
        box = preview.bounding_box()
        preview.click(position={"x": box["width"] * 0.25, "y": box["height"] * 0.75})

        left, top = (int(value) for value in subject.input_value().split(","))
        self.assertAlmostEqual(left, 25, delta=3)
        self.assertAlmostEqual(top, 75, delta=3)
        # the pin follows, and moves with the keyboard too
        self.assertEqual(pin.get_attribute("aria-valuetext"), f"{left}%, {top}%")
        pin.focus()
        page.keyboard.press("ArrowRight")
        self.assertEqual(subject.input_value(), f"{left + 1},{top}")

    def show_image_field(self):
        page = self.page
        preview = page.locator("#subject-image-preview-id_image")
        # the tab holding the image field, and its collapsed fieldset
        pane = preview.evaluate("preview => preview.closest('[role=tabpanel]').id")
        page.locator(f'.b-underline-nav .b-tab[aria-controls="{pane}"]').click()
        preview.evaluate("preview => { preview.closest('details').open = true }")
        expect(preview).to_be_visible()
        return preview

    def test_the_template_has_no_inline_styles(self):
        field = self.page.locator(".form-row.field-image").first
        self.assertEqual(field.locator("[style]:not(.baton-subject-pin)").count(), 0)

    def test_a_generated_image_goes_in_the_file_input(self):
        page = self.page
        # a 1x1 png, as the service answers
        png = base64.b64encode(
            bytes.fromhex(
                "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082"
            )
        ).decode()
        requests = []

        def answer(route):
            requests.append(route.request.post_data_json)
            route.fulfill(status=200, content_type="application/json", body=json.dumps({"data": {"base64Image": png}, "success": True}))

        page.route("**/baton/generate-image/", answer)
        self.show_image_field()
        page.locator("#generate-image-image").click()
        dialog = page.locator("dialog.baton-modal[open]")
        expect(dialog.locator(".baton-modal-title")).to_have_text("Generate image from AI")
        # a description is needed
        dialog.locator(".baton-modal-action").click()
        expect(dialog.locator("textarea")).to_have_attribute("aria-invalid", "true")
        dialog.locator("textarea").fill("A cat")
        dialog.locator("select").select_option("2")
        dialog.locator(".baton-modal-action").click()
        expect(dialog.locator(".baton-ai-image-preview img")).to_be_visible()
        self.assertEqual(requests[0]["prompt"], "A cat")
        self.assertEqual(requests[0]["format"], "2")
        expect(dialog.locator(".baton-modal-action")).to_have_text("Use image")
        dialog.locator(".baton-modal-action").click()
        expect(page.locator("dialog.baton-modal")).to_have_count(0)
        self.assertEqual(page.locator("#id_image").evaluate("input => input.files[0].name"), "ai_image.png")

    def test_the_alt_text_fills_its_field(self):
        page = self.page
        requests = []

        def answer(route):
            requests.append(route.request.post_data_json)
            route.fulfill(status=200, content_type="application/json", body=json.dumps({"data": {"description": "A <b>face</b>"}, "success": True}))

        page.route("**/baton/vision/", answer)
        self.show_image_field()
        page.locator("#id_image_alt").fill("")
        page.locator("#vision-button-id_image").click()
        expect(page.locator("#id_image_alt")).to_have_value("A <b>face</b>")
        self.assertEqual(requests[0]["chars"], 20)
        self.assertTrue(requests[0]["url"])
        # a filled field is left as it is
        page.locator("#vision-button-id_image").click()
        expect(page.locator(".baton-toast", has_text="already filled in")).to_be_visible()
        self.assertEqual(len(requests), 1)

    def test_new_inline_rows_get_working_buttons(self):
        page = self.page
        page.locator(".b-underline-nav .b-tab", has_text="Activities").click()
        rows = page.locator("input[data-baton-ai-image][name^=news-activity]:not([name*=__prefix__])")
        before = rows.count()

        page.locator("#news-activity-content_type-object_id-group .add-row a").click()
        expect(rows).to_have_count(before + 1)

        name = rows.nth(before).get_attribute("name")
        page.locator(f'[id="generate-image-{name}"]').click()
        expect(page.locator("dialog.baton-modal[open] .baton-modal-title")).to_have_text("Generate image from AI")


@override_settings(BATON={**settings.BATON, **CREDENTIALS, "AI": {**CREDENTIALS["AI"], "ENABLE_IMAGE_GENERATION": False}})
class TestBatonAiImageInputWithoutGeneration(FakeAICatalogMixin, PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def test_no_generation_buttons_but_the_vision_one(self):
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        page = self.page
        self.assertGreater(page.locator("input[data-baton-ai-image]").count(), 1)
        expect(page.locator('[id^="generate-image-"]')).to_have_count(0)
        expect(page.locator("#vision-button-id_image")).to_have_count(1)


@override_settings(BATON={**settings.BATON, "BATON_CLIENT_ID": None, "BATON_CLIENT_SECRET": None})
class TestBatonAiImageWithoutCredentials(PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def test_no_ai_button_the_subject_still(self):
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        page = self.page
        expect(page.locator("[id^=generate-image-]")).to_have_count(0)
        expect(page.locator("[id^=vision-button-]")).to_have_count(0)
        # the pin of the subject does not need Baton AI
        expect(page.locator(".baton-subject-pin")).not_to_have_count(0)
