"""Unavailable models warn visibly and disable only their own AI controls."""
from unittest.mock import patch

from django.conf import settings
from django.test import override_settings
from playwright.sync_api import expect

from baton.ai_catalog import ModelCatalog
from .utils import PlaywrightTestCase


MODEL = {"id": "infomaniak:working", "provider": "infomaniak", "code": "working",
         "label": "Working model", "capabilities": ["text", "vision", "json", "image_generation"]}
AI = {**settings.BATON["AI"], "DYNAMIC_MODELS": True,
      **{f"{feature}_MODEL": MODEL["id"] for feature in
         ("TRANSLATIONS", "CORRECTIONS", "SUMMARIZATIONS", "VISION", "TAG_SUGGESTIONS", "IMAGES")}}


@override_settings(BATON={**settings.BATON, "BATON_CLIENT_ID": "e2e", "BATON_CLIENT_SECRET": "e2e",
                         "AI": {**AI, "TRANSLATIONS_MODEL": "infomaniak:retired"}})
class TestUnavailableModel(PlaywrightTestCase):
    @patch("baton.ai_catalog.get_model_catalog", return_value=ModelCatalog((MODEL,)))
    def test_warning_persists_and_other_features_still_work(self, _catalog):
        self.login("/admin/news/news/2/change/")
        self.wait_baton_ready()
        page = self.page
        warning = page.locator(".baton-ai-warnings [role=status]")
        expect(warning).to_have_count(1)
        expect(warning).to_contain_text("infomaniak:retired")
        expect(warning).to_be_visible()
        self.assertTrue(warning.evaluate("element => element.closest('#content') !== null"))
        heading = page.locator("#content > .titles-and-tools, #content > h1").first.bounding_box()
        self.assertGreaterEqual(warning.bounding_box()["y"], heading["y"] + heading["height"])
        expect(page.locator("#translate-tool")).to_have_count(0)
        expect(page.locator("a[data-baton-button]", has_text="Summarize from")).to_have_count(1)
        expect(page.locator("#vision-button-id_image")).to_have_count(1)
        self.assertEqual(page.evaluate("Baton.AI.config.ai.translationsModel"), "infomaniak:retired")
        self.assertEqual(page.evaluate("Baton.AI.config.ai.summarizationsModel"), MODEL["id"])


@override_settings(BATON={**settings.BATON, "BATON_CLIENT_ID": "e2e", "BATON_CLIENT_SECRET": "e2e",
                         "AI": {**AI, "SUMMARIZATIONS_MODEL": "infomaniak:retired",
                                "VISION_MODEL": "infomaniak:retired", "IMAGES_MODEL": "infomaniak:retired",
                                "TAG_SUGGESTIONS_MODEL": "infomaniak:retired"}})
class TestUnavailableFieldTools(PlaywrightTestCase):
    @patch("baton.ai_catalog.get_model_catalog", return_value=ModelCatalog((MODEL,)))
    def test_unavailable_field_tools_are_not_offered(self, _catalog):
        self.login("/admin/news/news/2/change/")
        self.wait_baton_ready()
        page = self.page
        expect(page.locator(".baton-ai-warnings [role=status]")).to_have_count(1)
        expect(page.locator(".baton-ai-warnings li")).to_have_count(4)
        expect(page.locator("#translate-tool")).to_have_count(1)
        expect(page.locator("a[data-baton-button]", has_text="Summarize from")).to_have_count(0)
        expect(page.locator("[id^=vision-button-]")).to_have_count(0)
        expect(page.locator("[id^=generate-image-]")).to_have_count(0)
