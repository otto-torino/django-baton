from baton.models import BatonTheme

from .utils import PlaywrightTestCase


class TestBatonTheme(PlaywrightTestCase):
    viewport = {"width": 1920, "height": 1280}

    def setUp(self):
        super().setUp()
        self.login()
        self.wait_baton_ready()

    def test_theme(self):
        theme = self.page.locator("html").get_attribute("data-theme")
        self.assertIn(theme, ["light", "dark"])

    def test_the_scheme_follows_the_theme_not_the_system(self):
        # the system in dark mode: the admin of Django declares both schemes,
        # and the scrollbars and native controls followed it under the light theme
        for theme in ("light", "dark"):
            with self.subTest(theme=theme):
                context = self.browser.new_context(viewport=self.viewport, color_scheme="dark")
                context.add_init_script(f"localStorage.setItem('baton-theme', '{theme}')")
                page = context.new_page()
                page.goto(self.url("/admin/"))
                page.fill("#id_username", "admin")
                page.fill("#id_password", "admin")
                page.click("input[type=submit]")
                page.wait_for_selector("body.baton-ready")

                self.assertEqual(page.locator("html").get_attribute("data-theme"), theme)
                self.assertEqual(
                    page.evaluate("getComputedStyle(document.documentElement).colorScheme"),
                    theme,
                )
                # the logo of the theme: the dark one on the light header, the white one on the dark
                logo = {"light": "logo_dark.png", "dark": "logo.png"}[theme]
                self.assertEqual(page.locator("#site-name img:visible").count(), 1)
                self.assertTrue(page.locator("#site-name img:visible").get_attribute("src").endswith(logo))
                context.close()

    def variable(self, page, name):
        return page.evaluate(f"getComputedStyle(document.documentElement).getPropertyValue('{name}').trim()")

    def test_the_active_theme_applies_in_both_themes(self):
        # Violet, from the fixture
        BatonTheme.objects.filter(pk=1).update(active=True)
        for theme in ("light", "dark"):
            with self.subTest(theme=theme):
                context = self.browser.new_context(viewport=self.viewport)
                context.add_init_script(f"localStorage.setItem('baton-theme', '{theme}')")
                page = context.new_page()
                page.goto(self.url("/admin/"))
                page.fill("#id_username", "admin")
                page.fill("#id_password", "admin")
                page.click("input[type=submit]")
                page.wait_for_selector("body.baton-ready")
                self.assertEqual(self.variable(page, "--baton-accent"), "#8250df")
                self.assertEqual(self.variable(page, "--baton-radius"), "0.75rem")
                # the primary buttons take the color; the links get lighter in the dark theme
                page.goto(self.url("/admin/news/news/"))
                page.wait_for_selector("body.baton-ready")
                self.assertEqual(page.locator(".object-tools a.addlink, .b-btn-primary").first.evaluate("e => getComputedStyle(e).backgroundColor"), "rgb(130, 80, 223)")
                link = self.variable(page, "--baton-link")
                self.assertEqual(link == "#8250df", theme == "light", link)
                context.close()

    def test_the_form_of_a_theme_previews_it(self):
        page = self.page
        page.goto(self.url("/admin/baton/batontheme/add/"))
        self.wait_baton_ready()
        self.assertNotEqual(self.variable(page, "--baton-accent"), "#8250df")
        page.fill("#id_accent", "#8250df")
        page.select_option("#id_radius", "large")
        page.select_option("#id_density", "compact")
        self.assertEqual(self.variable(page, "--baton-accent"), "#8250df")
        self.assertEqual(self.variable(page, "--baton-radius"), "0.75rem")
        self.assertEqual(page.locator("html").get_attribute("data-density"), "compact")
        # the picker follows the text, and the text the picker
        self.assertEqual(page.locator("#id_accent + .baton-color-picker").input_value(), "#8250df")
        page.locator("#id_primary + .baton-color-picker").fill("#1a7f37")
        self.assertEqual(page.locator("#id_primary").input_value(), "#1a7f37")
        self.assertEqual(self.variable(page, "--baton-primary"), "#1a7f37")
        # no spell check on the fields that are not prose
        self.assertEqual(page.locator("#correct-id_accent").count(), 0)

    def test_an_empty_color_shows_its_fallback(self):
        page = self.page
        page.goto(self.url("/admin/baton/batontheme/1/change/"))
        self.wait_baton_ready()
        # the dark primary of the fixture is empty: the swatch shows the color
        # it falls back to (the placeholder), not the black of an empty picker
        field = page.locator("#id_primary_dark")
        self.assertEqual(field.input_value(), "")
        placeholder = field.get_attribute("placeholder")
        self.assertRegex(placeholder, r"^#[0-9a-f]{6}$")
        self.assertEqual(page.locator("#id_primary_dark + .baton-color-picker").input_value(), placeholder)

    def test_the_preview_follows_light_and_dark(self):
        page = self.page
        page.goto(self.url("/admin/baton/batontheme/add/"))
        self.wait_baton_ready()
        page.evaluate("document.documentElement.setAttribute('data-theme', 'light')")
        page.fill("#id_accent", "#0e7490")
        page.fill("#id_accent_dark", "#22d3ee")
        self.assertEqual(self.variable(page, "--baton-accent"), "#0e7490")
        # switching to the dark theme: its own accent
        page.evaluate("document.documentElement.setAttribute('data-theme', 'dark')")
        page.wait_for_function("getComputedStyle(document.documentElement).getPropertyValue('--baton-accent').trim() === '#22d3ee'")

    def test_the_extra_css_is_previewed(self):
        page = self.page
        page.goto(self.url("/admin/baton/batontheme/add/"))
        self.wait_baton_ready()
        page.fill("#id_css", ":root { --baton-sidebar-bg: #7c2d12; }")
        page.wait_for_function("getComputedStyle(document.documentElement).getPropertyValue('--baton-sidebar-bg').trim() === '#7c2d12'")
