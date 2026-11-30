from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonModelSwitcher(PlaywrightTestCase):
    """The switch between the models of an app, beside the model in the breadcrumbs."""

    viewport = {"width": 1400, "height": 900}

    def open(self, path):
        page = self.login(path)
        self.wait_baton_ready()
        trigger = page.locator("#header .breadcrumbs .baton-model-switcher-trigger")
        expect(trigger).to_be_visible()
        trigger.click()
        panel = page.locator("#baton-model-switcher")
        expect(panel).to_be_visible()
        # the search takes the focus on the toggle event, a moment after the click
        expect(panel.locator("[data-baton-model-switcher-search]")).to_be_focused()
        return page, trigger, panel

    def test_on_the_list_beside_the_current_crumb(self):
        page, trigger, panel = self.open("/admin/news/news/")
        expect(page.locator("#header .breadcrumbs li:has(.baton-model-switcher-trigger)")).to_have_attribute("aria-current", "page")
        expect(trigger).to_have_attribute("aria-expanded", "true")
        # the models of the app, the current one marked; the search has the focus
        items = panel.locator("[data-baton-model-switcher-item]")
        expect(items).to_have_text(["Articles", "Categories", "Tags"])
        expect(items.first).to_have_attribute("aria-current", "page")
        expect(panel.locator("[data-baton-model-switcher-search]")).to_be_focused()

    def test_the_search_and_the_keyboard(self):
        page, trigger, panel = self.open("/admin/news/news/1/change/")
        # on a change form, beside the link to the list
        expect(page.locator("#header .breadcrumbs li:has(.baton-model-switcher-trigger)").locator("a")).to_have_text("Articles")
        page.keyboard.type("categ")
        expect(panel.locator("[data-baton-model-switcher-item]:visible")).to_have_text(["Categories"])
        page.keyboard.type("zzz")
        expect(panel.locator("[data-baton-model-switcher-empty]")).to_be_visible()
        panel.locator("[data-baton-model-switcher-search]").fill("")
        page.keyboard.press("ArrowDown")
        page.keyboard.press("ArrowDown")
        expect(panel.locator("[data-baton-model-switcher-item]").nth(1)).to_be_focused()
        page.keyboard.press("Enter")
        page.wait_for_url("**/admin/news/category/")

    def test_no_switch_for_an_app_with_one_model(self):
        page = self.login("/admin/auth/user/")
        self.wait_baton_ready()
        # Authentication has users and groups: two models
        expect(page.locator(".baton-model-switcher-trigger")).to_be_visible()
        page.goto(self.url("/admin/baton/batontheme/"))
        self.wait_baton_ready()
        expect(page.locator(".baton-model-switcher-trigger")).to_have_count(0)
