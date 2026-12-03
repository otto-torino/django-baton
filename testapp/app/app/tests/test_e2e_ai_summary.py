"""The AI summaries: the button sits under the target field, and needs a source."""

import json

from django.conf import settings
from django.test import override_settings
from playwright.sync_api import expect

from .utils import PlaywrightTestCase


# the buttons show up only with the credentials, which the CI does not have: the tests answer the requests to the service themselves
# fake credentials: the static catalog of the models, no request to the service
@override_settings(BATON={**settings.BATON, "BATON_CLIENT_ID": "e2e", "BATON_CLIENT_SECRET": "e2e",
                         "AI": {**settings.BATON["AI"], "DYNAMIC_MODELS": False}})
class TestBatonAiSummary(PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def summary_button(self):
        return self.page.locator("button[data-baton-button]", has_text="Summarize from")

    def test_the_button_sits_under_the_target_field(self):
        self.login("/admin/news/news/2/change/")
        self.wait_baton_ready()
        button = self.summary_button()
        expect(button).to_have_count(1)
        expect(button).to_contain_text("Body [en]")
        expect(self.page.locator(".field-body_summary").locator("button[data-baton-button]", has_text="Summarize from")).to_have_count(1)
        # beside the counter of django-editor-js, under the editor
        expect(self.page.locator("#id_body_summary_footer .baton-field-actions").locator("button[data-baton-button]", has_text="Summarize from")).to_have_count(1)

    def test_the_target_keeps_its_correction_button(self):
        self.login("/admin/news/news/2/change/")
        self.wait_baton_ready()
        # beside its label, not inside it (it would be part of the name of the field)
        row = self.page.locator('.baton-field-label-row:has(label[for="id_body_summary"])')
        expect(row.locator("button.baton-ai-correct")).to_have_count(1)
        expect(self.page.locator('label[for="id_body_summary"] button')).to_have_count(0)

    def test_a_source_opens_the_dialog(self):
        self.login("/admin/news/news/2/change/")
        self.wait_baton_ready()
        self.summary_button().click()
        dialog = self.page.locator("dialog.baton-modal[open]")
        expect(dialog).to_be_visible()
        expect(dialog.locator(".baton-modal-title")).to_have_text("Summarize in - Body summary")
        # the options of the ModelAdmin
        expect(dialog.locator('input[type="number"]')).to_have_value("80")
        expect(dialog.locator('input[type="checkbox"]')).to_be_checked()

    def test_the_summary_fills_the_target(self):
        self.login("/admin/news/news/2/change/")
        self.wait_baton_ready()
        requests = []

        def answer(route):
            requests.append(route.request.post_data_json)
            route.fulfill(status=200, content_type="application/json", body=json.dumps({"data": {"summary": "<p>Short</p>"}, "success": True}))

        self.page.route("**/baton/summarize/", answer)
        self.summary_button().click()
        dialog = self.page.locator("dialog.baton-modal[open]")
        dialog.locator('input[type="number"]').fill("30")
        dialog.locator(".baton-modal-action").click()
        expect(self.page.locator("dialog.baton-modal")).to_have_count(0)
        self.assertEqual(requests[0]["words"], 30)
        self.assertTrue(requests[0]["useBulletedList"])
        # through the adapter of django-editor-js
        self.assertIn("Short", self.page.locator("#id_body_summary").input_value())

    def test_an_api_error_is_a_toast(self):
        self.login("/admin/news/news/2/change/")
        self.wait_baton_ready()
        self.page.route(
            "**/baton/summarize/",
            lambda route: route.fulfill(status=503, content_type="application/json", body=json.dumps({"data": {"message": "No credits"}, "success": False})),
        )
        self.summary_button().click()
        self.page.locator("dialog.baton-modal[open] .baton-modal-action").click()
        expect(self.page.locator(".baton-toast-danger")).to_contain_text("No credits")
        # the dialog stays, to try again
        expect(self.page.locator("dialog.baton-modal[open]")).to_be_visible()

    def test_an_empty_source_warns_instead(self):
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        self.summary_button().click()
        expect(self.page.locator(".baton-toast-warning")).to_have_text("To generate “Body summary”, fill in the field “Body [en]” first")
        expect(self.page.locator("dialog.baton-modal")).to_have_count(0)
