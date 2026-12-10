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

    def test_the_default_index_title_follows_the_language(self):
        # translated when it is shown, not once at the import in the language of LANGUAGE_CODE
        from django.utils import translation

        with translation.override("en"):
            self.assertEqual(str(default_config["INDEX_TITLE"]), "Site administration")
        with translation.override("it"):
            self.assertEqual(str(default_config["INDEX_TITLE"]), "Amministrazione sito")
        with translation.override("fr"):
            self.assertEqual(str(default_config["INDEX_TITLE"]), "Site d’administration")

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
    """The tabs of the admin home, as the project declares them (BATON['DASHBOARD_TABS'])."""

    def tabs(self, tabs):
        from django.conf import settings
        from django.test import override_settings

        from baton.templatetags.baton_tags import baton_dashboard_tabs

        with override_settings(BATON={**settings.BATON, "DASHBOARD_TABS": tabs}):
            return baton_dashboard_tabs()

    def test_no_tabs_by_default(self):
        self.assertIsNone(default_config["DASHBOARD_TABS"])
        self.assertEqual(self.tabs(None), [])
        self.assertEqual(self.tabs([]), [])

    def test_the_tabs_of_the_project_in_their_order(self):
        tabs = self.tabs([
            {"label": "Overview", "template": "app/dashboard_example.html", "context": {"message": "Hi."}},
            {"label": "Applications", "apps": True},
            # icon and lazy are for Baton 6
            {"label": "AI", "icon": "sparkles", "template": "app/dashboard_example.html", "lazy": True},
        ])
        self.assertEqual([tab["label"] for tab in tabs], ["Overview", "Applications", "AI"])
        self.assertEqual([tab["id"] for tab in tabs], ["overview", "applications", "ai"])
        self.assertEqual([tab["apps"] for tab in tabs], [False, True, False])
        self.assertEqual(tabs[0]["context"], {"message": "Hi."})

    def test_the_ids_are_unique(self):
        tabs = self.tabs([
            {"label": "Stats", "template": "a.html"},
            {"label": "Stats", "template": "b.html"},
            {"label": "✨", "template": "c.html"},
        ])
        self.assertEqual([tab["id"] for tab in tabs], ["stats", "stats-2", "tab-3"])

    def test_a_tab_needs_a_label_and_one_content(self):
        from django.core.exceptions import ImproperlyConfigured

        for tab in ({"template": "a.html"}, {"label": "Nothing"}, {"label": "Both", "template": "a.html", "apps": True}):
            with self.subTest(tab=tab), self.assertRaises(ImproperlyConfigured):
                self.tabs([tab])
