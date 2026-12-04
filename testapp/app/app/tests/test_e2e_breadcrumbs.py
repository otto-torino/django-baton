from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonLegacyBreadcrumbs(PlaywrightTestCase):
    """The breadcrumbs of a template written for Django before 5.1 (a <div> of
    links separated by &rsaquo;, news/tag/change_form.html): a list, as Django's."""

    viewport = {"width": 1400, "height": 900}

    def test_a_list_of_crumbs(self):
        page = self.login("/admin/news/tag/1/change/")
        self.wait_baton_ready()
        expect(page.locator("#header div.breadcrumbs")).to_have_count(0)
        crumbs = page.locator("#header ol.breadcrumbs > li")
        expect(crumbs).to_have_count(4)
        # the last one on its own, not glued to a separator
        expect(crumbs.last).to_have_text("Art")
        expect(crumbs.last).to_have_attribute("aria-current", "page")
        self.assertNotIn("›", page.locator("#header ol.breadcrumbs").text_content())
        expect(crumbs.nth(2).locator("a")).to_have_text("Tags")
        # the switches find their crumbs: the model beside its link
        expect(crumbs.nth(2).locator(".baton-model-switcher-trigger")).to_be_visible()
