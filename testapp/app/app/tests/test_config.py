from baton.config import default_config, get_config
from django.test import TestCase


class TestBatonConfig(TestCase):
    def test_default_config(self):
        self.assertEqual(default_config["SITE_TITLE"], "Baton")
        self.assertEqual(default_config["INDEX_TITLE"], "Site administration")
        self.assertEqual(default_config["CONFIRM_UNSAVED_CHANGES"], True)
        self.assertEqual(default_config["SHOW_MULTIPART_UPLOADING"], True)
        self.assertEqual(default_config["ENABLE_IMAGES_PREVIEW"], True)
        self.assertEqual(default_config["CHANGELIST_FILTERS_IN_MODAL"], True)

    def test_get_config(self):
        self.assertEqual(get_config("SITE_HEADER"), "Baton Test App")
        self.assertEqual(get_config("SITE_TITLE"), "Baton Test App")
        self.assertEqual(get_config("INDEX_TITLE"), "Baton administration")
        self.assertEqual(get_config("CONFIRM_UNSAVED_CHANGES"), False)
        self.assertEqual(get_config("SHOW_MULTIPART_UPLOADING"), True)
        self.assertEqual(get_config("ENABLE_IMAGES_PREVIEW"), True)
        self.assertEqual(get_config("CHANGELIST_FILTERS_IN_MODAL"), True)
        self.assertEqual(len(get_config("MENU")), 4)
        self.assertEqual(get_config("MENU")[0]["type"], "title")
        self.assertEqual(get_config("SUPPORT_HREF"), "mailto:mail@otto.to.it")
        self.assertEqual(get_config("POWERED_BY"), "Otto srl")
        self.assertEqual(
            get_config("COPYRIGHT"),
            'Copyright © 2026 <a href="https://www.otto.srl">Otto srl</a>',
        )


class TestRetiredAIModels(TestCase):
    def test_a_retired_model_is_preserved_without_switching_providers(self):
        from baton.ai import AIModels
        from baton.templatetags.baton_tags import get_ai_models

        config = {
            "SUMMARIZATIONS_MODEL": AIModels.BATON_GPT_3_5_TURBO,
            "CORRECTIONS_MODEL": AIModels.BATON_GPT_4_TURBO,
            "TRANSLATIONS_MODEL": AIModels.BATON_GPT_4O,
        }

        models = get_ai_models(config)

        self.assertEqual(models["SUMMARIZATIONS_MODEL"], AIModels.BATON_GPT_3_5_TURBO)
        self.assertEqual(models["CORRECTIONS_MODEL"], AIModels.BATON_GPT_4_TURBO)
        self.assertEqual(models["TRANSLATIONS_MODEL"], AIModels.BATON_GPT_4O)
        self.assertNotIn(AIModels.BATON_GPT_3_5_TURBO, AIModels.text_models)


class TestDashboardTabs(TestCase):
    """The tabs of the admin home, from ANALYTICS and AI."""

    def tabs(self, **baton):
        from django.conf import settings
        from django.test import override_settings

        from baton.templatetags.baton_tags import baton_dashboard_tabs

        config = {
            **settings.BATON,
            "BATON_CLIENT_ID": None,
            "BATON_CLIENT_SECRET": None,
            **baton,
        }
        with override_settings(BATON=config):
            return baton_dashboard_tabs()

    def test_no_tabs_by_default(self):
        self.assertIsNone(default_config["ANALYTICS"])
        self.assertEqual(self.tabs(), [])

    def test_analytics_embeds_the_shared_link(self):
        (tab,) = self.tabs(ANALYTICS={"PLAUSIBLE_URL": "https://plausible.io/share/example.com?auth=abc"})

        self.assertEqual(tab["id"], "analytics")
        self.assertEqual(tab["plausible_url"], "https://plausible.io/share/example.com?auth=abc&embed=true")
        self.assertEqual(tab["plausible_script"], "https://plausible.io/js/embed.host.js")
        self.assertEqual(tab["height"], 1600)

    def test_a_self_hosted_plausible_serves_its_own_script(self):
        (tab,) = self.tabs(
            ANALYTICS={"PLAUSIBLE_URL": "https://stats.example.com/share/site?auth=x&embed=false&theme=dark", "HEIGHT": 900}
        )

        # embed and theme are Baton's: the theme follows the admin
        self.assertEqual(tab["plausible_url"], "https://stats.example.com/share/site?auth=x&embed=true")
        self.assertEqual(tab["plausible_script"], "https://stats.example.com/js/embed.host.js")
        self.assertEqual(tab["height"], 900)

    def test_ai_with_the_credentials_or_the_templates_of_the_project(self):
        (tab,) = self.tabs(BATON_CLIENT_ID="id", BATON_CLIENT_SECRET="secret")
        self.assertEqual((tab["id"], tab["stats"], tab["templates"]), ("ai", True, []))

        (tab,) = self.tabs(AI={"DASHBOARD_TEMPLATES": ["app/dashboard_ai.html"]})
        self.assertEqual((tab["id"], tab["stats"], tab["templates"]), ("ai", False, ["app/dashboard_ai.html"]))

    def test_analytics_comes_first(self):
        tabs = self.tabs(
            ANALYTICS={"PLAUSIBLE_URL": "https://plausible.io/share/example.com?auth=abc"},
            BATON_CLIENT_ID="id",
            BATON_CLIENT_SECRET="secret",
        )
        self.assertEqual([tab["id"] for tab in tabs], ["analytics", "ai"])
