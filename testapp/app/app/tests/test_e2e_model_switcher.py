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
        expect(panel.locator("[data-baton-switcher-search]")).to_be_focused()
        return page, trigger, panel

    def test_on_the_list_beside_the_current_crumb(self):
        page, trigger, panel = self.open("/admin/news/news/")
        expect(page.locator("#header .breadcrumbs li:has(.baton-model-switcher-trigger)")).to_have_attribute("aria-current", "page")
        expect(trigger).to_have_attribute("aria-expanded", "true")
        # the models of the app, the current one marked; the search has the focus
        items = panel.locator("[data-baton-switcher-item]")
        expect(items).to_have_text(["Articles", "Categories", "Tags"])
        expect(items.first).to_have_attribute("aria-current", "page")
        expect(panel.locator("[data-baton-switcher-search]")).to_be_focused()

    def test_the_search_and_the_keyboard(self):
        page, trigger, panel = self.open("/admin/news/news/1/change/")
        # on a change form, beside the link to the list
        expect(page.locator("#header .breadcrumbs li:has(.baton-model-switcher-trigger)").locator("a")).to_have_text("Articles")
        page.keyboard.type("categ")
        expect(panel.locator("[data-baton-switcher-item]:visible")).to_have_text(["Categories"])
        page.keyboard.type("zzz")
        expect(panel.locator("[data-baton-switcher-empty]")).to_be_visible()
        panel.locator("[data-baton-switcher-search]").fill("")
        page.keyboard.press("ArrowDown")
        page.keyboard.press("ArrowDown")
        expect(panel.locator("[data-baton-switcher-item]").nth(1)).to_be_focused()
        page.keyboard.press("Enter")
        page.wait_for_url("**/admin/news/category/")

    def test_no_switch_for_an_app_with_one_model(self):
        # Accounts has only the users of the testapp, Authentication only the groups
        page = self.login("/admin/app/user/")
        self.wait_baton_ready()
        expect(page.locator(".baton-model-switcher-trigger")).to_have_count(0)
        page.goto(self.url("/admin/auth/group/"))
        self.wait_baton_ready()
        expect(page.locator(".baton-model-switcher-trigger")).to_have_count(0)


class TestBatonObjectSwitcher(PlaywrightTestCase):
    """The switch between the objects of a model, beside the object on its change form."""

    viewport = {"width": 1400, "height": 900}

    def test_beside_the_object_with_a_search_on_the_server(self):
        from news.models import News

        current = News.objects.order_by("pk").first()
        other = News.objects.exclude(pk=current.pk).order_by("pk").first()
        page = self.login(f"/admin/news/news/{current.pk}/change/")
        self.wait_baton_ready()
        trigger = page.locator("#header .breadcrumbs .baton-object-switcher-trigger")
        # beside the last crumb, the object
        expect(page.locator("#header .breadcrumbs li:has(.baton-object-switcher-trigger)")).to_have_attribute("aria-current", "page")
        trigger.click()
        panel = page.locator("#baton-object-switcher")
        expect(panel.locator("[data-baton-switcher-search]")).to_be_focused()
        expect(panel.locator("[data-baton-switcher-item]")).to_have_count(News.objects.count())
        expect(panel.locator("[aria-current=page]")).to_have_text(str(current))
        # the search goes to the server (the search fields of the admin)
        with page.expect_response(lambda response: "object-switch" in response.url):
            page.keyboard.type(str(other)[:8])
        expect(panel.locator("[data-baton-switcher-item]")).to_have_text([str(other)])
        page.keyboard.press("Enter")
        page.wait_for_url(f"**/admin/news/news/{other.pk}/change/")

    def test_no_switch_for_a_model_with_one_object(self):
        from baton.models import BatonTheme

        theme = BatonTheme.objects.get()
        page = self.login(f"/admin/baton/batontheme/{theme.pk}/change/")
        self.wait_baton_ready()
        expect(page.locator(".baton-object-switcher-trigger")).to_have_count(0)
