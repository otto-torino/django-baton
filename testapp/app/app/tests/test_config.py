from baton.config import default_config, get_config
from django.test import TestCase


class TestBatonConfig(TestCase):
    def test_default_config(self):
        self.assertEqual(default_config["SITE_TITLE"], "Baton")
        self.assertEqual(default_config["INDEX_TITLE"], "Site administration")
        self.assertEqual(default_config["CONFIRM_UNSAVED_CHANGES"], True)
        self.assertEqual(default_config["SHOW_MULTIPART_UPLOADING"], True)
        self.assertEqual(default_config["ENABLE_IMAGES_PREVIEW"], True)
        self.assertIsNone(default_config["DASHBOARD_TABS"])
        self.assertEqual(default_config["SELECT_SEARCH_THRESHOLD"], 20)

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
        self.assertIn('alt="Baton Test App"', get_config("SITE_HEADER"))
        self.assertEqual(get_config("SITE_TITLE"), "Baton Test App")
        self.assertEqual(get_config("INDEX_TITLE"), "Baton administration")
        self.assertEqual(get_config("CONFIRM_UNSAVED_CHANGES"), False)
        self.assertEqual(get_config("SHOW_MULTIPART_UPLOADING"), True)
        self.assertEqual(get_config("ENABLE_IMAGES_PREVIEW"), True)
        self.assertEqual(len(get_config("MENU")), 3)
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

    def tabs(self, tabs, user=None, request=True):
        from django.conf import settings
        from django.contrib.auth.models import AnonymousUser
        from django.test import RequestFactory, override_settings

        from baton.templatetags.baton_tags import baton_dashboard_tabs

        context = {}
        if request:
            context["request"] = RequestFactory().get("/admin/")
            context["request"].user = user or AnonymousUser()
        with override_settings(BATON={**settings.BATON, "DASHBOARD_TABS": tabs}):
            return baton_dashboard_tabs(context)

    def test_no_tabs_by_default(self):
        self.assertIsNone(default_config["DASHBOARD_TABS"])
        self.assertEqual(self.tabs(None), [])
        self.assertEqual(self.tabs([]), [])

    def test_the_tabs_of_the_project_in_their_order(self):
        tabs = self.tabs([
            {"label": "Overview", "icon": "chart-line", "template": "dashboard/example.html", "context": {"a": 1}},
            {"label": "Applications", "apps": True},
            {"label": "AI", "template": "dashboard/ai.html", "lazy": True},
        ])
        self.assertEqual([tab["label"] for tab in tabs], ["Overview", "Applications", "AI"])
        self.assertEqual([tab["id"] for tab in tabs], ["overview", "applications", "ai"])
        self.assertEqual([tab["icon"] for tab in tabs], ["chart-line", None, None])
        self.assertEqual([tab["apps"] for tab in tabs], [False, True, False])
        self.assertEqual(tabs[0]["context"], {"a": 1})
        # only the lazy one is loaded apart, from its place in the list
        self.assertEqual([tab["url"] for tab in tabs], [None, None, "/baton/dashboard-tab/2/"])

    def test_the_ids_are_unique(self):
        tabs = self.tabs([
            {"label": "Stats", "template": "a.html"},
            {"label": "Stats", "template": "b.html"},
            {"label": "✨", "template": "c.html"},
        ])
        self.assertEqual([tab["id"] for tab in tabs], ["stats", "stats-2", "tab-3"])

    def test_a_tab_for_some_users(self):
        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import Permission

        alice = get_user_model().objects.create_user("alice", is_staff=True)
        bob = get_user_model().objects.create_user("bob", is_staff=True)
        bob.user_permissions.add(Permission.objects.get(codename="view_news"))
        bob = get_user_model().objects.get(pk=bob.pk)
        config = [
            {"label": "Overview", "template": "a.html"},
            # one of the permissions is enough, as in the MENU
            {"label": "News", "template": "b.html", "perms": ["news.view_news", "news.add_news"]},
            {"label": "Alice", "template": "c.html", "visible": lambda request: request.user.username == "alice"},
            # both, when there are both
            {"label": "Both", "template": "d.html", "perms": ["news.view_news"],
             "visible": lambda request: request.user.username == "alice"},
            {"label": "Overview", "template": "e.html"},
        ]
        self.assertEqual([tab["label"] for tab in self.tabs(config, alice)], ["Overview", "Alice", "Overview"])
        bob_tabs = self.tabs(config, bob)
        self.assertEqual([tab["label"] for tab in bob_tabs], ["Overview", "News", "Overview"])
        # the ids are those of all the tabs: the second Overview stays overview-2
        self.assertEqual([tab["id"] for tab in bob_tabs], ["overview", "news", "overview-2"])
        # without a request, the tabs for everyone only
        self.assertEqual([tab["template"] for tab in self.tabs(config, request=False)], ["a.html", "e.html"])

    def test_who_sees_a_tab_is_said_right(self):
        from django.core.exceptions import ImproperlyConfigured

        for tab in (
            {"label": "A string", "template": "a.html", "perms": "news.view_news"},
            {"label": "Not names", "template": "a.html", "perms": [1]},
            {"label": "Not a function", "template": "a.html", "visible": True},
        ):
            with self.subTest(tab=tab), self.assertRaises(ImproperlyConfigured):
                self.tabs([tab])
        with self.assertRaises(ImproperlyConfigured):
            self.tabs([{"label": "Nowhere", "template": "a.html", "visible": "app.no_such_module.visible"}])

    def test_a_tab_needs_a_label_and_one_content(self):
        from django.core.exceptions import ImproperlyConfigured

        for tab in (
            {"template": "a.html"},
            {"label": "Nothing"},
            {"label": "Both", "template": "a.html", "apps": True},
            {"label": "Lazy apps", "apps": True, "lazy": True},
        ):
            with self.subTest(tab=tab), self.assertRaises(ImproperlyConfigured):
                self.tabs([tab])


class TestBatonIcons(TestCase):
    """The icons of an older MENU, mapped onto Lucide (baton/icons.py)."""

    def test_the_icons_of_older_menus(self):
        from baton.icons import FALLBACK, resolve_icon

        self.assertEqual(resolve_icon("settings"), "settings")
        # Material Symbols, Baton 5
        self.assertEqual(resolve_icon("people"), "users")
        self.assertEqual(resolve_icon("shopping_cart"), "shopping-cart")
        # Font Awesome classes, Baton 4: the name as it is, or its alias
        self.assertEqual(resolve_icon("fa fa-user"), "user")
        self.assertEqual(resolve_icon(" fa fa-shopping-cart"), "shopping-cart")
        self.assertEqual(resolve_icon("fa fa-bars"), "menu")
        self.assertEqual(resolve_icon("fa-solid fa-map-location-dot"), "map-pinned")
        self.assertEqual(resolve_icon("fa fas fa-file-lines"), "file-text")
        self.assertEqual(resolve_icon("fa fa-no-such-icon"), FALLBACK)
        self.assertEqual(resolve_icon(None), FALLBACK)
