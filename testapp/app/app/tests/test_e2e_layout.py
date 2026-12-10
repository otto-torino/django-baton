"""Layout checks that hold across the admin markup of every Django version.

Django 6.1 rewrote several admin templates (breadcrumbs as a list, titles
and object tools in a wrapper, the fields of a form row, a separate
widgets.css): these guard what Baton adapts to it.
"""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import override_settings
from playwright.sync_api import expect

from .utils import PlaywrightTestCase


def admin_change_path():
    # the fixture users have no fixed primary key: reloaded after the other
    # tests, the admin gets a new one
    return f"/admin/app/user/{get_user_model().objects.get(username='admin').pk}/change/"


# the accent of the page, as a computed background color
ACCENT = """() => {
  const probe = document.createElement('div')
  probe.style.backgroundColor = 'var(--baton-accent)'
  document.body.append(probe)
  const color = getComputedStyle(probe).backgroundColor
  probe.remove()
  return color
}"""

class TestBatonLayout(PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def test_breadcrumbs_in_the_header(self):
        page = self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        crumbs = page.locator("#header .breadcrumbs li")
        # no "Home": the brand leads there
        expect(crumbs.first).to_have_text("Home")
        expect(crumbs.first).to_be_hidden()
        expect(page.locator("#header .breadcrumbs li:visible").first).to_have_text("News")
        expect(crumbs.last).to_have_attribute("aria-current", "page")
        # Django >= 6.1 renders them as a list: no list markers
        markers = page.evaluate(
            """Array.from(document.querySelectorAll('.breadcrumbs li'))
                .filter(li => getComputedStyle(li).display === 'list-item')
                .length"""
        )
        self.assertEqual(markers, 0)

    def test_the_title_of_a_change_form_is_its_object(self):
        page = self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        title = page.locator("#content h1").first
        expect(title).to_contain_text("#1")
        expect(page.locator(".titles p").first).to_contain_text("Article")

    def test_fields_of_a_row_stay_side_by_side(self):
        page = self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()

        category = page.locator(".fieldBox.field-category").bounding_box()
        link = page.locator(".fieldBox.field-link").bounding_box()
        self.assertAlmostEqual(category["y"], link["y"], delta=5)
        self.assertLess(category["x"], link["x"])

    def test_selector_widget_keeps_its_width(self):
        # Django >= 6.1 loads widgets.css on its own: Baton blanks it
        page = self.login("/admin/")
        self.wait_baton_ready()
        # goto waits for the window load event, when SelectFilter2 builds the widget
        page.goto(self.url(admin_change_path()))
        self.wait_baton_ready()
        # the user of the testapp has its form in tabs
        page.locator(".b-underline-nav .b-tab", has_text="Permissions").click()

        available = page.locator(".field-groups .selector-available").bounding_box()
        self.assertLessEqual(available["width"], 350)

    def test_change_form_actions_stay_above_the_tabs(self):
        page = self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()

        actions = page.locator("#content-main form .actions")
        expect(actions).to_be_visible()
        tabs = page.locator(".b-underline-nav").bounding_box()
        self.assertLess(actions.bounding_box()["y"], tabs["y"])

    @override_settings(BATON={**settings.BATON, "MESSAGES_TOASTS": False})
    def test_messages_are_above_the_title(self):
        # without toasts (the testapp has them for all): a banner at the top of
        # the content
        page = self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        page.locator("input[name=_continue]").first.click()
        self.wait_baton_ready()
        messages = page.locator(".messagelist")
        expect(messages).to_be_visible()
        title = page.locator("#content h1").first.bounding_box()
        box = messages.bounding_box()
        self.assertLessEqual(box["y"] + box["height"], title["y"])
        self.assertTrue(messages.evaluate("ul => !!ul.closest('#content-start')"))

    def test_a_group_of_radios_is_a_segmented_control(self):
        page = self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        labels = page.locator("#id_status label")
        initial = page.locator("#id_status input:checked").get_attribute("id")
        # the options side by side, on one line: measured all in one frame, as
        # the editors above the field may still move the page between two
        # measures
        tops = page.evaluate(
            """Array.from(document.querySelectorAll('#id_status label'))
                .map(label => Math.round(label.getBoundingClientRect().top))"""
        )
        self.assertEqual(len(tops), labels.count())
        self.assertEqual(len(set(tops)), 1)
        # a click on a segment chooses it; the arrows move the choice
        labels.nth(1).click()
        self.assertTrue(page.locator("#id_status_1").is_checked())
        # the chosen one filled with the accent, the others not
        accent = page.evaluate(ACCENT)
        self.assertEqual(labels.nth(1).evaluate("e => getComputedStyle(e).backgroundColor"), accent)
        self.assertNotEqual(labels.nth(2).evaluate("e => getComputedStyle(e).backgroundColor"), accent)
        page.keyboard.press("ArrowRight")
        self.assertTrue(page.locator("#id_status_2").is_checked())
        # the form as it was: no unsaved changes to stop the next page
        page.locator(f"label[for={initial}]").click()

    def test_a_yes_no_field_is_a_segmented_control(self):
        # the fixture has no pk for its user: each test reloads it with a new one
        admin = get_user_model().objects.get(username="admin")
        page = self.login(f"/admin/app/user/{admin.pk}/change/")
        self.wait_baton_ready()
        page.locator(".b-underline-nav .b-tab", has_text="Permissions").click()
        box = page.locator("#id_is_staff")
        label = page.locator("label[for=id_is_staff]")
        # the label above, as the other fields; the control wide enough for "No | Yes"
        self.assertLess(label.bounding_box()["y"], box.bounding_box()["y"])
        self.assertGreater(box.bounding_box()["width"], 60)
        self.assertEqual(box.evaluate("e => getComputedStyle(e, '::after').content"), '"Yes"')
        # the current answer filled with the accent, the other not
        accent = page.evaluate(ACCENT)
        segments = {
            side: box.evaluate(f"e => getComputedStyle(e, '::{side}').backgroundColor") for side in ("before", "after")
        }
        chosen, other = ("after", "before") if box.is_checked() else ("before", "after")
        self.assertEqual(segments[chosen], accent)
        self.assertNotEqual(segments[other], accent)
        # still a checkbox: a click and the space bar change the answer
        checked = box.is_checked()
        box.click()
        self.assertEqual(box.is_checked(), not checked)
        page.keyboard.press("Space")
        self.assertEqual(box.is_checked(), checked)


class TestBatonTranslations(PlaywrightTestCase):
    """Baton.translations overrides the strings of the JS: flat, or by language as in Baton 5."""

    def test_flat_by_language_and_the_keys_of_baton_5(self):
        self.login("/en/admin/")
        self.wait_baton_ready()
        t = lambda key: self.page.evaluate(f"Baton.t({key!r})")  # noqa: E731
        self.assertEqual(t("close"), "Close")
        self.page.evaluate("Baton.translations = { close: 'Shut' }")
        self.assertEqual(t("close"), "Shut")
        # by language: the one of the page wins, the others are ignored
        self.page.evaluate("Baton.translations = { en: { close: 'Done' }, it: { close: 'Chiudi tutto' } }")
        self.assertEqual(t("close"), "Done")
        # a key of Baton 5 that Baton 6 renamed
        self.page.evaluate("Baton.translations = { en: { lightTheme: 'Day' } }")
        self.assertEqual(t("themeLight"), "Day")
