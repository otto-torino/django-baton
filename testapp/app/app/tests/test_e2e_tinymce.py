"""TinyMCE in Baton AI through an editor adapter (the Category description)."""

from django.conf import settings
from django.test import override_settings
from playwright.sync_api import expect

from .test_e2e_ai_tools import answer
from .utils import FakeAICatalogMixin, PlaywrightTestCase, TEST_AI_MODELS


# fake credentials: a made-up catalog of the service (FakeAICatalogMixin), no request to it
@override_settings(BATON={**settings.BATON, "BATON_CLIENT_ID": "e2e", "BATON_CLIENT_SECRET": "e2e",
                         "AI": {**settings.BATON["AI"], **TEST_AI_MODELS}})
class TestBatonTinyMceAdapter(FakeAICatalogMixin, PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def setUp(self):
        super().setUp()
        self.login("/admin/news/category/1/change/")
        self.wait_baton_ready()
        self.page.wait_for_function("window.tinyMCE && tinyMCE.get('id_description') && tinyMCE.get('id_description').initialized")

    def content(self):
        return self.page.evaluate("tinyMCE.get('id_description').getContent()")

    def test_the_adapter_is_registered(self):
        page = self.page
        self.assertIn("tinymce", page.evaluate("Baton.AI.getEditorAdapters().map((adapter) => adapter.name)"))
        self.assertEqual(page.evaluate("Baton.AI.getEditorFields()"), ["id_description"])

    def test_a_correction_goes_into_the_editor(self):
        page = self.page
        page.evaluate("tinyMCE.get('id_description').setContent('<p>A descripton with a typo</p>')")
        requests = []
        answer(page, "correct", {"text": "<p>A description with a typo</p>"}, requests)
        page.locator("#correct-id_description").click()
        dialog = page.locator("dialog.baton-modal[open]")
        expect(dialog).to_be_visible()
        # the text of the editor was sent, through the adapter
        self.assertIn("descripton", requests[0]["text"])
        dialog.locator(".baton-modal-action").click()
        expect(page.locator("dialog.baton-modal")).to_have_count(0)
        self.assertEqual(self.content(), "<p>A description with a typo</p>")
