from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings

from baton.models import BatonTheme
from baton.theme import clean, get_theme, theme_css, validate_color


class TestBatonTheme(TestCase):
    def setUp(self):
        get_user_model().objects.create_superuser("theme", "theme@example.com", "theme")
        self.client.login(username="theme", password="theme")

    def test_colors_are_css_colors(self):
        for value in ("#0969da", "#fff", "rebeccapurple", "rgb(9 105 218)", "oklch(0.6 0.2 260)"):
            validate_color(value)
        for value in ("red; } body { display: none", "</style><script>", "url(x)x", ""):
            with self.assertRaises(ValidationError, msg=value):
                validate_color(value)

    def test_invalid_values_are_dropped(self):
        theme = clean({"primary": "red;}", "accent": "#0969da", "radius": "huge", "density": "compact", "font": "Inter; x{"})
        self.assertEqual(theme, {
            "primary": "", "accent": "#0969da", "primary_dark": "", "accent_dark": "", "sidebar": "", "sidebar_dark": "",
            "surface": "", "surface_dark": "", "radius": "", "density": "compact", "font": "", "font_size": "", "css": "",
        })

    def test_the_style_of_a_theme(self):
        css = theme_css(clean({"accent": "#8250df", "radius": "large", "font": "Inter, sans-serif", "css": "a { color: red } </style>"}))
        self.assertIn("--baton-theme-accent: #8250df;", css)
        self.assertIn("--baton-radius: 0.75rem;", css)
        self.assertIn("--baton-font-sans: Inter, sans-serif;", css)
        self.assertNotIn("--baton-theme-primary", css)
        # the extra CSS cannot close the <style>
        self.assertNotIn("</style>", css)

    def test_the_model_validates_its_colors(self):
        with self.assertRaises(ValidationError):
            BatonTheme(name="Broken", accent="red; } body {").full_clean()

    @override_settings(BATON={**settings.BATON, "THEME": {"ACCENT": "#0969da", "RADIUS": "small"}})
    def test_the_active_theme_replaces_the_settings(self):
        self.assertEqual(get_theme()["accent"], "#0969da")
        BatonTheme.objects.create(name="Violet", accent="#8250df", active=True)
        theme = get_theme()
        self.assertEqual(theme["accent"], "#8250df")
        # an empty value keeps the one of the settings
        self.assertEqual(theme["radius"], "small")

    def test_no_theme_no_style(self):
        response = self.client.get("/admin/", follow=True)
        self.assertNotContains(response, 'id="baton-theme"')
        self.assertNotContains(response, "data-baton-accent")

    def test_the_page_carries_the_active_theme(self):
        BatonTheme.objects.create(name="Violet", primary="#8250df", accent="#8250df", density="compact", active=True)
        response = self.client.get("/admin/", follow=True)
        self.assertContains(response, " data-baton-primary data-baton-accent data-density=\"compact\">")
        self.assertContains(response, "--baton-theme-accent: #8250df;")

    def test_the_theme_tag_of_an_old_base_site_prints_nothing(self):
        # Baton 4 and 5 had {% baton_theme %} in the admin/base_site.html of the projects
        from django.template import Context, Template

        BatonTheme.objects.create(name="Violet", primary="#8250df", active=True)
        out = Template("{% load baton_tags %}<head>{% baton_theme %}</head>").render(Context({}))
        self.assertEqual(out, "<head></head>")
        out = Template("{% load baton_tags %}{% baton_theme as theme %}{{ theme.primary }}").render(Context({}))
        self.assertEqual(out, "#8250df")

    def test_the_colors_of_the_dark_theme(self):
        css = theme_css(clean({"primary": "#0f766e", "accent": "#0e7490", "accent_dark": "#22d3ee"}))
        self.assertIn("--baton-theme-accent: #0e7490;", css)
        self.assertIn(":root[data-theme='dark'] { --baton-theme-accent: #22d3ee; }", css)
        # a dark color without its light one: the light theme would have none
        self.assertEqual(clean({"accent_dark": "#22d3ee"})["accent_dark"], "")
        with self.assertRaises(ValidationError):
            BatonTheme(name="Dark only", accent_dark="#22d3ee").full_clean()

    def test_the_change_form_of_a_theme_is_in_that_theme(self):
        BatonTheme.objects.create(name="Active", accent="#0969da", active=True)
        edited = BatonTheme.objects.create(name="Edited", accent="#8250df", css=":root { --baton-sidebar-bg: #18181b; }")
        response = self.client.get(f"/admin/baton/batontheme/{edited.pk}/change/", follow=True)
        # the theme being edited, not the active one; its extra CSS apart, for the preview
        self.assertContains(response, "--baton-theme-accent: #8250df;")
        self.assertNotContains(response, "--baton-theme-accent: #0969da;")
        self.assertContains(response, 'id="baton-theme-extra"')
        self.assertContains(response, "--baton-sidebar-bg: #18181b;")
        # a new theme: the page without the active one
        response = self.client.get("/admin/baton/batontheme/add/", follow=True)
        self.assertNotContains(response, "--baton-theme-accent: #0969da;")
        # elsewhere, the active theme
        response = self.client.get("/admin/", follow=True)
        self.assertContains(response, "--baton-theme-accent: #0969da;")

    def test_the_color_of_the_sidebar(self):
        css = theme_css(clean({"sidebar": "#0b3a46"}))
        self.assertIn("--baton-theme-sidebar: #0b3a46;", css)
        # no color of its own in the dark theme: theme.css darkens this one
        self.assertNotIn("--baton-theme-sidebar-dark", css)
        css = theme_css(clean({"sidebar": "#e3f1f5", "sidebar_dark": "#082a34"}))
        self.assertIn("--baton-theme-sidebar-dark: #082a34;", css)
        self.assertEqual(clean({"sidebar_dark": "#082a34"})["sidebar_dark"], "")
        self.assertEqual(clean({"sidebar": "red;}"})["sidebar"], "")
        with self.assertRaises(ValidationError):
            BatonTheme(name="Dark only", sidebar_dark="#082a34").full_clean()

    def test_the_color_of_the_boxes(self):
        css = theme_css(clean({"surface": "#fbf8f1"}))
        self.assertIn("--baton-theme-surface: #fbf8f1;", css)
        self.assertNotIn("--baton-theme-surface-dark", css)
        css = theme_css(clean({"surface": "#fbf8f1", "surface_dark": "#1c1917"}))
        self.assertIn("--baton-theme-surface-dark: #1c1917;", css)
        self.assertEqual(clean({"surface_dark": "#1c1917"})["surface_dark"], "")
        self.assertEqual(clean({"surface": "red;}"})["surface"], "")
        with self.assertRaises(ValidationError):
            BatonTheme(name="Dark only", surface_dark="#1c1917").full_clean()

    def test_the_text_size(self):
        self.assertIn("--baton-font-size: 106.25%;", theme_css(clean({"font_size": "large"})))
        self.assertEqual(clean({"font_size": "huge"})["font_size"], "")
        self.assertEqual(theme_css(clean({})), "")

    @override_settings(BATON={**settings.BATON, "THEME": {"SURFACE": "#fbf8f1", "FONT_SIZE": "small"}})
    def test_the_page_carries_the_boxes_and_the_text_size(self):
        response = self.client.get("/admin/", follow=True)
        self.assertContains(response, " data-baton-surface")
        self.assertContains(response, "--baton-theme-surface: #fbf8f1;")
        self.assertContains(response, "--baton-font-size: 93.75%;")

    @override_settings(BATON={**settings.BATON, "THEME": {"SIDEBAR": "#0b3a46"}})
    def test_the_page_carries_the_color_of_the_sidebar(self):
        response = self.client.get("/admin/", follow=True)
        self.assertContains(response, " data-baton-sidebar")
        self.assertContains(response, "--baton-theme-sidebar: #0b3a46;")
