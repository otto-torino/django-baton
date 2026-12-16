import json
from types import SimpleNamespace
from unittest.mock import Mock, patch

import requests
from django.core.cache import cache
from django.test import RequestFactory, SimpleTestCase, override_settings

from baton.ai_catalog import ModelCatalog, configured_models, get_model_catalog, model_status
from baton.views import TranslateView


TEXT = {"id": "infomaniak:vendor/model", "provider": "infomaniak", "code": "vendor/model",
        "label": "Mistral", "capabilities": ["text"]}
VISION = {"id": "openai:vision", "provider": "openai", "code": "vision",
          "label": "Vision", "capabilities": ["text", "vision", "json"]}
CONFIG = {"BATON_CLIENT_ID": "catalog-test", "BATON_CLIENT_SECRET": "secret",
          "AI": {"ENABLE_TRANSLATIONS": True,
                 "ENABLE_CORRECTIONS": True, "ENABLE_IMAGE_GENERATION": False}}


@override_settings(BATON=CONFIG)
class CatalogTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def response(self, models):
        result = Mock()
        result.json.return_value = {"models": models}
        return result

    def test_feature_capabilities_and_provider_labels(self):
        catalog = ModelCatalog((TEXT, VISION))
        self.assertEqual(catalog.choices("VISION"), [("openai:vision", "Vision (openai)")])
        self.assertEqual(catalog.choices("TAG_SUGGESTIONS"), [("openai:vision", "Vision (openai)")])
        self.assertIsNone(catalog.resolve(TEXT["id"], "VISION"))

    def test_duplicate_codes_require_provider(self):
        other = {**TEXT, "id": "openai:vendor/model", "provider": "openai"}
        catalog = ModelCatalog((TEXT, other))
        self.assertIsNone(catalog.resolve("vendor/model", "TRANSLATIONS"))
        self.assertEqual(catalog.resolve(TEXT["id"], "TRANSLATIONS"), TEXT)

    @patch("baton.ai_catalog.requests.get")
    def test_discovery_is_signed_cached_and_separate_for_each_account(self, get):
        get.return_value = self.response([TEXT])
        self.assertEqual(get_model_catalog().models, (TEXT,))
        get_model_catalog()
        self.assertEqual(get.call_count, 1)
        headers = get.call_args.kwargs["headers"]
        self.assertEqual(headers["X-Client-Id"], "catalog-test")
        self.assertTrue(headers["X-Signature"])
        self.assertNotIn("secret", str(headers))
        with override_settings(BATON={**CONFIG, "BATON_CLIENT_ID": "another-account"}):
            get_model_catalog()
        self.assertEqual(get.call_count, 2)

    @patch("baton.ai_catalog.requests.get")
    def test_failed_refresh_retains_last_success_without_switching_model(self, get):
        config = {**CONFIG, "AI": {**CONFIG["AI"], "CATALOG_CACHE_TIMEOUT": 0}}
        get.side_effect = [self.response([TEXT]), requests.ConnectionError("offline")]
        with override_settings(BATON=config):
            get_model_catalog()
            catalog = get_model_catalog()
            self.assertTrue(catalog.stale)
            self.assertEqual(catalog.resolve(TEXT["id"], "TRANSLATIONS"), TEXT)
            self.assertTrue(catalog.error)
            get_model_catalog()
        self.assertEqual(get.call_count, 2)  # Failure backoff.

    @patch("baton.ai_catalog.requests.get")
    def test_empty_successful_catalog_retires_previous_models(self, get):
        config = {**CONFIG, "AI": {**CONFIG["AI"], "CATALOG_CACHE_TIMEOUT": 0}}
        get.side_effect = [self.response([TEXT]), self.response([])]
        with override_settings(BATON=config):
            get_model_catalog()
            catalog = get_model_catalog()
        self.assertFalse(catalog.stale)
        self.assertFalse(catalog.error)
        self.assertIsNone(catalog.resolve(TEXT["id"], "TRANSLATIONS"))

    @patch("baton.ai_catalog.requests.get")
    def test_malformed_catalog_never_becomes_a_success(self, get):
        get.return_value = self.response([{**TEXT, "id": "wrong"}])
        catalog = get_model_catalog()
        self.assertTrue(catalog.error)
        self.assertFalse(catalog.models)

    @patch("baton.ai_catalog.requests.get")
    def test_the_models_come_only_from_the_catalog_of_the_service(self, get):
        get.return_value = self.response([TEXT])
        # the setting of the static lists, removed, changes nothing
        with override_settings(BATON={**CONFIG, "AI": {"DYNAMIC_MODELS": False}}):
            self.assertEqual(get_model_catalog().models, (TEXT,))
        get.assert_called_once()

    @patch("baton.ai_catalog.requests.get")
    def test_missing_credentials_do_not_make_network_requests(self, get):
        with override_settings(BATON={"AI": {}}):
            self.assertTrue(get_model_catalog().error)
        get.assert_not_called()

    @patch("baton.ai_catalog.get_model_catalog", return_value=ModelCatalog((TEXT, VISION)))
    def test_only_affected_features_are_unavailable(self, _catalog):
        models = {f"{key}_MODEL": VISION["id"] for key in
                  ("TRANSLATIONS", "SUMMARIZATIONS", "CORRECTIONS", "VISION", "TAG_SUGGESTIONS", "IMAGES")}
        models["TRANSLATIONS_MODEL"] = "infomaniak:removed"
        unavailable, warnings = model_status(models)
        self.assertEqual(unavailable, ["TRANSLATIONS"])
        self.assertIn("infomaniak:removed", warnings[0])

    def test_there_is_no_default_model(self):
        models = configured_models({"TRANSLATIONS_MODEL": VISION["id"]})
        self.assertEqual(models["TRANSLATIONS_MODEL"], VISION["id"])
        self.assertEqual({key: value for key, value in models.items() if key != "TRANSLATIONS_MODEL"},
                         {f"{key}_MODEL": "" for key in
                          ("SUMMARIZATIONS", "CORRECTIONS", "VISION", "TAG_SUGGESTIONS", "IMAGES")})

    @patch("baton.ai_catalog.get_model_catalog", return_value=ModelCatalog((TEXT, VISION)))
    def test_a_feature_without_a_model_is_off_without_a_warning(self, _catalog):
        models = configured_models({"TRANSLATIONS_MODEL": VISION["id"], "CORRECTIONS_MODEL": VISION["id"]})
        unavailable, warnings = model_status(models)
        self.assertEqual(unavailable, ["SUMMARIZATIONS", "VISION", "TAG_SUGGESTIONS"])
        self.assertEqual(warnings, [])

    @patch("baton.ai_catalog.get_model_catalog", return_value=ModelCatalog(error="Catalog unavailable"))
    def test_missing_catalog_uses_one_warning_without_declaring_each_model_incompatible(self, _catalog):
        models = {f"{key}_MODEL": TEXT["id"] for key in
                  ("TRANSLATIONS", "SUMMARIZATIONS", "CORRECTIONS", "VISION", "TAG_SUGGESTIONS", "IMAGES")}
        unavailable, warnings = model_status(models)
        self.assertEqual(len(unavailable), 5)
        self.assertEqual(len(warnings), 1)
        self.assertIn("Catalog unavailable", warnings[0])
        self.assertNotIn("incompatible", warnings[0])


@override_settings(BATON=CONFIG)
class AIRequestTests(SimpleTestCase):
    def request(self, identifier=TEXT["id"]):
        request = RequestFactory().post("/translate/", data=json.dumps({"items": [], "model": identifier}),
                                        content_type="application/json")
        request.user = SimpleNamespace(is_active=True, is_staff=True)
        return request

    @patch("baton.views.requests.post")
    @patch("baton.views.get_model_catalog", return_value=ModelCatalog(()))
    def test_removed_model_blocks_request_without_calling_any_provider(self, _catalog, post):
        response = TranslateView.as_view()(self.request())
        self.assertEqual(response.status_code, 503)
        self.assertIn(TEXT["id"], json.loads(response.content)["data"]["message"])
        post.assert_not_called()

    @patch("baton.views.requests.post")
    def test_a_request_without_a_model_never_reaches_the_service(self, post):
        response = TranslateView.as_view()(self.request(""))
        self.assertEqual(response.status_code, 503)
        self.assertIn("no AI model is selected", json.loads(response.content)["data"]["message"])
        post.assert_not_called()

    @patch("baton.views.requests.post", side_effect=requests.Timeout())
    @patch("baton.views.get_model_catalog", return_value=ModelCatalog((TEXT,), stale=True))
    def test_stale_catalog_allows_call_but_timeout_never_retries_another_provider(self, _catalog, post):
        response = TranslateView.as_view()(self.request("vendor/model"))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(post.call_count, 1)
        self.assertEqual(post.call_args.kwargs["json"]["model"], TEXT["id"])

    @patch("baton.views.requests.post")
    @patch("baton.views.get_model_catalog", return_value=ModelCatalog((TEXT,)))
    def test_upstream_model_error_is_returned_without_changing_provider(self, _catalog, post):
        post.return_value.status_code = 502
        post.return_value.json.return_value = {"message": "Infomaniak is unavailable"}
        response = TranslateView.as_view()(self.request())
        self.assertEqual(response.status_code, 502)
        self.assertEqual(json.loads(response.content)["data"]["message"], "Infomaniak is unavailable")
        self.assertEqual(post.call_count, 1)

    @patch("baton.views.requests.post")
    def test_anonymous_requests_are_still_rejected(self, post):
        request = self.request()
        request.user.is_staff = False
        request.get_host = lambda: "testserver"
        response = TranslateView.as_view()(request)
        self.assertEqual(response.status_code, 302)
        post.assert_not_called()


@override_settings(BATON=CONFIG)
class AIStatsTests(SimpleTestCase):
    """{% baton_ai_stats %}: drawn by the server, no script, no CDN."""

    def render(self, language="en"):
        from django.template import Context, Template
        from django.utils import translation

        with translation.override(language):
            return Template("{% load baton_tags %}{% baton_ai_stats %}").render(Context({}))

    def test_the_chart_and_the_features(self):
        from datetime import date

        today = date.today().isoformat()
        payload = {"budget": "12.345", "translations": {today: {"count": 3, "price": "0.5"}},
                   "summarizations": {today: {"count": 1, "price": 0.25}}}
        response = Mock(status_code=200)
        response.json.return_value = payload
        with patch("baton.templatetags.baton_tags.requests.get", return_value=response) as get:
            html = self.render("it")
        self.assertTrue(get.call_args.args[0].endswith("/stats/"))
        self.assertIn("timeout", get.call_args.kwargs)
        self.assertEqual(html.count('class="baton-ai-stats-day"'), 15)
        # today € 0.75: the scale goes up to the round € 0.80, the bar of today is
        # stacked by feature, in the order of the table, from the baseline up;
        # the attributes are numbers with a dot, in every language
        self.assertIn('x="281.00" y="37.50" width="18.00" height="62.50" class="baton-ai-stats-segment baton-ai-stats-series-1"', html)
        self.assertIn('x="281.00" y="6.25" width="18.00" height="31.25" class="baton-ai-stats-segment baton-ai-stats-series-2"', html)
        self.assertEqual(html.count("baton-ai-stats-segment "), 2)
        self.assertIn("<span>€ 0,40</span>", html)
        self.assertIn("€ 0,80</span>", html)
        self.assertNotIn("<script", html)
        # the amounts in the format of the language, the features translated,
        # each with the color of its segments
        self.assertIn("€ 12,34", html)
        self.assertIn('baton-ai-stats-swatch baton-ai-stats-series-1" aria-hidden="true"></span>Traduzioni', html)

    def test_an_error_of_the_service(self):
        response = Mock(status_code=403)
        response.json.return_value = {"message": "Subscription expired"}
        with patch("baton.templatetags.baton_tags.requests.get", return_value=response):
            html = self.render()
        self.assertIn("Subscription expired", html)
        self.assertNotIn("baton-ai-stats-day", html)
