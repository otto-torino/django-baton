from django.conf import settings
from django.test import override_settings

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


# the color of a CSS color, as the screen shows it: [r, g, b]
RGB = """(color) => {
  const context = document.createElement('canvas').getContext('2d')
  context.fillStyle = color
  context.fillRect(0, 0, 1, 1)
  return [...context.getImageData(0, 0, 1, 1).data].slice(0, 3)
}"""


def luminance(rgb):
    def channel(value):
        value /= 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(value) for value in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(one, other):
    light, dark = sorted((luminance(one), luminance(other)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


class TestBatonThemeSidebar(PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def open(self, theme):
        context = self.browser.new_context(viewport=self.viewport)
        context.add_init_script(f"localStorage.setItem('baton-theme', '{theme}')")
        page = context.new_page()
        page.goto(self.url("/admin/"))
        page.fill("#id_username", "admin")
        page.fill("#id_password", "admin")
        page.click("input[type=submit]")
        page.wait_for_selector("body.baton-ready")
        # a page with its voice in the sidebar
        page.goto(self.url("/admin/news/news/"))
        page.wait_for_selector("body.baton-ready")
        return context, page

    def colors(self, page):
        """The background of the sidebar, the text of a voice and of the current one, of a heading."""
        sidebar = page.locator(".baton-sidebar")
        style = lambda locator, prop: page.evaluate(RGB, locator.evaluate(f"e => getComputedStyle(e).{prop}"))  # noqa: E731
        return {
            "bg": style(sidebar, "backgroundColor"),
            "fg": style(sidebar.locator(".b-nav-item:not([aria-current])").first, "color"),
            "muted": style(sidebar.locator(".b-nav-heading").first, "color"),
            "current": style(sidebar.locator(".b-nav-item[aria-current='page']").first, "color")
            if sidebar.locator(".b-nav-item[aria-current='page']").count() else None,
        }

    def test_a_dark_sidebar_gets_light_text_in_both_themes(self):
        BatonTheme.objects.create(name="Ocean", sidebar="#0b3a46", active=True)
        for theme in ("light", "dark"):
            with self.subTest(theme=theme):
                context, page = self.open(theme)
                colors = self.colors(page)
                if theme == "light":
                    self.assertEqual(colors["bg"], [11, 58, 70])
                # the dark theme: the same color, no lighter than its surfaces
                self.assertLess(luminance(colors["bg"]), 0.06)
                for name in ("fg", "current"):
                    self.assertGreater(luminance(colors[name]), luminance(colors["bg"]))
                    self.assertGreaterEqual(contrast(colors[name], colors["bg"]), 7, name)
                self.assertGreaterEqual(contrast(colors["muted"], colors["bg"]), 4.5)
                context.close()

    def test_a_light_sidebar_gets_dark_text_and_is_darkened_in_the_dark_theme(self):
        BatonTheme.objects.create(name="Wood", sidebar="#e3e9d2", active=True)
        context, page = self.open("light")
        colors = self.colors(page)
        self.assertEqual(colors["bg"], [227, 233, 210])
        self.assertLess(luminance(colors["fg"]), luminance(colors["bg"]))
        self.assertGreaterEqual(contrast(colors["fg"], colors["bg"]), 7)
        self.assertGreaterEqual(contrast(colors["muted"], colors["bg"]), 4.5)
        context.close()

        context, page = self.open("dark")
        colors = self.colors(page)
        # not a light sidebar on a dark page: its hue, darkened, and light text
        self.assertLess(luminance(colors["bg"]), 0.06)
        self.assertGreater(colors["bg"][1], colors["bg"][2])
        self.assertGreaterEqual(contrast(colors["fg"], colors["bg"]), 7)
        context.close()

    def test_the_sidebar_of_the_dark_theme_when_given(self):
        BatonTheme.objects.create(name="Ocean", sidebar="#e3f1f5", sidebar_dark="#082a34", active=True)
        context, page = self.open("dark")
        self.assertEqual(self.colors(page)["bg"], [8, 42, 52])
        context.close()

    def test_the_extra_css_still_changes_the_derived_colors(self):
        BatonTheme.objects.create(name="Ocean", sidebar="#0b3a46", css=":root { --baton-sidebar-fg: #ffd700; }", active=True)
        context, page = self.open("light")
        self.assertEqual(self.colors(page)["fg"], [255, 215, 0])
        context.close()

    def test_the_form_of_a_theme_previews_the_sidebar(self):
        context, page = self.open("light")
        page.goto(self.url("/admin/baton/batontheme/add/"))
        page.wait_for_selector("body.baton-ready")
        page.fill("#id_sidebar", "#2e1065")
        self.assertEqual(self.colors(page)["bg"], [46, 16, 101])
        self.assertGreater(luminance(self.colors(page)["fg"]), 0.8)
        # the dark theme, switched while editing: a light color darkened
        page.fill("#id_sidebar", "#c4b5fd")
        page.evaluate("document.documentElement.setAttribute('data-theme', 'dark')")
        self.assertLess(luminance(self.colors(page)["bg"]), 0.06)
        page.fill("#id_sidebar_dark", "#2e1065")
        self.assertEqual(self.colors(page)["bg"], [46, 16, 101])
        page.evaluate("document.documentElement.setAttribute('data-theme', 'light')")
        # the picker beside it
        self.assertEqual(page.locator("#id_sidebar + .baton-color-picker").input_value(), "#c4b5fd")
        page.fill("#id_sidebar", "")
        self.assertEqual(self.colors(page)["bg"], [255, 255, 255])
        context.close()



@override_settings(BATON={**settings.BATON, "THEME": {"PRIMARY": "#127f51", "SIDEBAR": "#0075ae", "DENSITY": "compact"}})
class TestBatonThemeFormWithSettings(PlaywrightTestCase):
    viewport = TestBatonThemeSidebar.viewport
    open = TestBatonThemeSidebar.open
    colors = TestBatonThemeSidebar.colors

    def test_an_empty_field_previews_the_value_of_the_settings(self):
        context, page = self.open("light")
        page.goto(self.url("/admin/baton/batontheme/add/"))
        page.wait_for_selector("body.baton-ready")
        # a new theme has no values: the page keeps the ones of BATON['THEME'],
        # as it will once the theme is saved, not the colors of Baton
        self.assertEqual(self.colors(page)["bg"], [0, 117, 174])
        primary = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--baton-primary').trim()")
        self.assertEqual(primary, "#127f51")
        self.assertEqual(page.locator("html").get_attribute("data-density"), "compact")
        # the placeholders and the swatches show them too
        self.assertEqual(page.get_attribute("#id_sidebar", "placeholder"), "#0075ae")
        self.assertEqual(page.locator("#id_sidebar + .baton-color-picker").input_value(), "#0075ae")
        self.assertEqual(page.locator("#id_primary + .baton-color-picker").input_value(), "#127f51")
        # a color of the theme, then erased: back to the one of the settings
        page.fill("#id_sidebar", "#2e1065")
        self.assertEqual(self.colors(page)["bg"], [46, 16, 101])
        page.fill("#id_sidebar", "")
        self.assertEqual(self.colors(page)["bg"], [0, 117, 174])
        context.close()

class TestBatonThemeSurfaceAndText(TestBatonThemeSidebar):
    def tokens(self, page):
        """The color of the boxes and of their headers, as RGB."""
        resolve = """(name) => {
          const probe = document.createElement('div')
          probe.style.color = `var(${name})`
          document.body.append(probe)
          const color = getComputedStyle(probe).color
          probe.remove()
          return color
        }"""
        return {name: page.evaluate(RGB, page.evaluate(resolve, f"--baton-{name}")) for name in ("surface", "muted")}

    def test_the_color_of_the_boxes(self):
        BatonTheme.objects.create(name="Paper", surface="#fbf8f1", active=True)
        context, page = self.open("light")
        tokens = self.tokens(page)
        self.assertEqual(tokens["surface"], [251, 248, 241])
        # their headers a step darker, with the same color
        self.assertLess(luminance(tokens["muted"]), luminance(tokens["surface"]))
        self.assertGreater(tokens["muted"][0], tokens["muted"][2])
        self.assertEqual(self.tokens(page)["surface"], page.evaluate(RGB, page.locator(".b-card, .module").first.evaluate("e => getComputedStyle(e).backgroundColor")))
        context.close()
        # the dark theme: the same color darkened, the headers a step lighter
        context, page = self.open("dark")
        tokens = self.tokens(page)
        self.assertLess(luminance(tokens["surface"]), 0.03)
        self.assertGreater(luminance(tokens["muted"]), luminance(tokens["surface"]))
        context.close()

    def test_the_boxes_of_the_dark_theme_when_given(self):
        BatonTheme.objects.create(name="Paper", surface="#fbf8f1", surface_dark="#1c1917", active=True)
        context, page = self.open("dark")
        self.assertEqual(self.tokens(page)["surface"], [28, 25, 23])
        context.close()

    def test_the_text_size(self):
        BatonTheme.objects.create(name="Large", font_size="large", active=True)
        context, page = self.open("light")
        self.assertEqual(page.evaluate("getComputedStyle(document.documentElement).fontSize"), "17px")
        # everything in rem follows: the header
        self.assertEqual(page.locator("header").first.bounding_box()["height"], 68)
        context.close()

    def test_the_form_of_a_theme_previews_the_boxes_and_the_text_size(self):
        context, page = self.open("light")
        page.goto(self.url("/admin/baton/batontheme/add/"))
        page.wait_for_selector("body.baton-ready")
        page.fill("#id_surface", "#fbf8f1")
        self.assertEqual(self.tokens(page)["surface"], [251, 248, 241])
        page.evaluate("document.documentElement.setAttribute('data-theme', 'dark')")
        self.assertLess(luminance(self.tokens(page)["surface"]), 0.03)
        page.fill("#id_surface_dark", "#1c1917")
        self.assertEqual(self.tokens(page)["surface"], [28, 25, 23])
        page.evaluate("document.documentElement.setAttribute('data-theme', 'light')")
        page.fill("#id_surface", "")
        self.assertEqual(self.tokens(page)["surface"], [255, 255, 255])
        page.select_option("#id_font_size", "small")
        self.assertEqual(page.evaluate("getComputedStyle(document.documentElement).fontSize"), "15px")
        page.select_option("#id_font_size", "")
        self.assertEqual(page.evaluate("getComputedStyle(document.documentElement).fontSize"), "16px")
        context.close()
