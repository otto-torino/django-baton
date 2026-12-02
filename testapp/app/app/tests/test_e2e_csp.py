"""Baton under a Content Security Policy based on nonces (Django >= 6.0)."""

import copy
from unittest import mock, skipUnless

import django
from django.conf import settings
from django.test import override_settings

from baton.admin import ChoicesDropdownFilter
from news.admin import NewsAdmin

from .test_e2e_layout import admin_change_path
from .utils import PlaywrightTestCase

RECORD_VIOLATIONS = """
window.__cspViolations = [];
document.addEventListener('securitypolicyviolation', function (e) {
    window.__cspViolations.push(e.violatedDirective + ' ' + (e.blockedURI || 'inline') + ' ' + (e.sourceFile || '').split('/').pop() + ':' + e.lineNumber);
});
"""


def csp_settings():
    if django.VERSION < (6, 0):
        return {}
    from django.utils.csp import CSP

    templates = copy.deepcopy(settings.TEMPLATES)
    templates[0]["OPTIONS"]["context_processors"].append(
        "django.template.context_processors.csp"
    )
    return {
        "MIDDLEWARE": [
            *settings.MIDDLEWARE,
            "django.middleware.csp.ContentSecurityPolicyMiddleware",
            # the nonce where django-admin-rangefilter looks for it
            "app.csp.RequestCspNonceMiddleware",
        ],
        "TEMPLATES": templates,
        "SECURE_CSP": {
            "default-src": [CSP.SELF],
            "script-src": [CSP.SELF, CSP.NONCE],
            "style-src": [CSP.SELF, CSP.NONCE],
            "style-src-attr": [CSP.UNSAFE_INLINE],
            # Baton 6 asks nothing of Google: no fonts.googleapis.com, no fonts.gstatic.com
            "font-src": [CSP.SELF],
            "img-src": [CSP.SELF, "data:", "https:"],
        },
    }


@skipUnless(django.VERSION >= (6, 0), "Django's CSP support needs Django >= 6.0")
@override_settings(**csp_settings())
class TestBatonCsp(PlaywrightTestCase):
    def setUp(self):
        super().setUp()
        self.context.add_init_script(RECORD_VIOLATIONS)

    def test_pages_render_without_violations(self):
        self.login("/admin/")
        pages = (
            "/admin/",
            admin_change_path(),
            # the filters of django-admin-rangefilter
            "/admin/news/news/",
            # the AI image input and the Editor.js iframes of dj-editor-js
            "/admin/news/news/1/change/",
            "/admin/news/news/add/",
        )
        for path in pages:
            self.page.goto(self.url(path))
            self.wait_baton_ready()
            self.assertTrue(self.page.url.endswith(path), self.page.url)

            # baton.css is applied under the policy: the header has its own background
            background = self.page.evaluate(
                "getComputedStyle(document.querySelector('#header')).backgroundColor"
            )
            self.assertNotEqual(background, "rgba(0, 0, 0, 0)", path)
            # the frames too, once their content has loaded
            self.page.wait_for_load_state("load")
            for frame in self.page.frames:
                self.assertEqual(
                    frame.evaluate("window.__cspViolations || []"), [], f"{path} {frame.url}"
                )

    def test_the_tabs_of_the_dashboard(self):
        # Plausible: its iframe and its script, from the host the policy allows
        from django.utils.csp import CSP

        from .test_e2e_index import UNREACHABLE_PLAUSIBLE
        from .test_views import WITH_TABS

        plausible = "http://127.0.0.1:9"
        policy = csp_settings()["SECURE_CSP"]
        policy = {**policy, "script-src": [*policy["script-src"], plausible], "frame-src": [CSP.SELF, plausible]}
        with self.settings(SECURE_CSP=policy, BATON={**WITH_TABS, "ANALYTICS": UNREACHABLE_PLAUSIBLE}):
            self.login("/admin/")
            self.wait_baton_ready()
            self.page.locator(".baton-dashboard-tabs [role=tab]").nth(1).click()
            self.page.wait_for_selector("#ai-dashboard-example-title")
            self.assertEqual(self.page.evaluate("window.__cspViolations"), [])

    def test_the_theme_form_previews_under_the_policy(self):
        # the extra CSS goes in a <style> with the nonce: its new text applies
        self.login("/admin/baton/batontheme/add/")
        self.wait_baton_ready()
        self.page.fill("#id_css", ":root { --baton-sidebar-bg: #7c2d12; }")
        self.page.fill("#id_accent", "#8250df")
        self.page.wait_for_function(
            "getComputedStyle(document.documentElement).getPropertyValue('--baton-sidebar-bg').trim() === '#7c2d12'"
        )
        self.assertEqual(self.page.evaluate("window.__cspViolations"), [])

    def test_language_switcher(self):
        # on mobile the plain language form is shown, baton submits it on change
        self.page.set_viewport_size({"width": 480, "height": 800})
        self.login("/admin/")
        self.page.wait_for_url(lambda url: "/login/" not in url)
        self.wait_baton_ready()
        self.page.select_option("#baton-language-switcher", "it")
        self.page.wait_for_url("**/it/admin/")
        self.wait_baton_ready()
        self.assertEqual(self.page.evaluate("window.__cspViolations"), [])

    def test_dropdown_filter(self):
        # a dropdown filter navigates on change, baton handles it
        list_filter = (("status", ChoicesDropdownFilter),)
        with mock.patch.object(NewsAdmin, "list_filter", list_filter):
            self.login("/admin/news/news/")
            self.page.wait_for_url(lambda url: "/login/" not in url)
            self.wait_baton_ready()
            # the filters are in a drawer
            self.page.click(".changelist-filter-toggler")
            self.page.locator("#changelist-filter select[data-baton-dropdown-filter]").select_option(
                label="draft"
            )
            self.page.wait_for_url(lambda url: url.endswith("/admin/news/news/?status__exact=1"))
            self.wait_baton_ready()
            self.assertEqual(self.page.evaluate("window.__cspViolations"), [])
