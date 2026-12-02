from django.test import override_settings
from playwright.sync_api import expect

from .test_views import WITHOUT_TABS
from .utils import PlaywrightTestCase


# the apps on the dashboard: without its tabs, whatever the environment gives
@override_settings(BATON=WITHOUT_TABS)
class TestBatonPages(PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def setUp(self):
        super().setUp()
        self.login()
        self.wait_baton_ready()

    def visit(self, path):
        self.page.goto(self.url(path))
        self.wait_baton_ready()

    def test_the_apps_as_boxes(self):
        page = self.page
        news = page.locator(".b-app-card.app-news")
        # the models of an app in the order of Django: by name
        expect(news.locator(".b-app-model")).to_have_text(["Articles", "Categories", "Tags"])
        expect(news.locator(".model-news .addlink")).to_have_attribute("href", "/en/admin/news/news/add/")
        # the icon of the menu voice of each model
        expect(news.locator(".b-nav-icon svg")).to_have_count(3)
        # the index of an app: its title, one column
        self.visit("/en/admin/news/")
        expect(page.locator("#content h1")).to_have_text("News administration")
        expect(page.locator(".b-app-grid.is-single")).to_have_count(1)

    def test_delete_confirmation(self):
        page = self.page
        self.visit("/en/admin/news/news/1/delete/")
        expect(page.locator("#content h1")).to_contain_text("Glen Hansard")
        box = page.locator(".baton-danger-box")
        # what goes with the article (attachments, videos, activities), not the article itself
        expect(box.locator(".baton-delete-summary li")).to_have_count(3)
        # the list of the objects is folded away
        objects = box.locator("#deleted-objects")
        expect(objects).to_be_hidden()
        box.locator(".baton-deleted-details > summary").click()
        expect(objects).to_be_visible()
        # "No, take me back" goes back
        box.locator(".cancel-link").click()
        self.wait_baton_ready()
        self.assertTrue(page.url.endswith("/"))
        self.assertNotIn("/delete/", page.url)

    def test_history_as_a_timeline(self):
        page = self.page
        # no history in the fixture: an empty state
        self.visit("/en/admin/news/news/1/history/")
        expect(page.locator("#change-history .baton-timeline-item")).to_have_count(0)
        expect(page.locator("#change-history")).to_contain_text("doesn’t have a change history")
        # a change saved from the admin
        self.visit("/en/admin/news/news/1/change/")
        page.locator("input[name=_continue]").first.click()
        self.wait_baton_ready()
        self.visit("/en/admin/news/news/1/history/")
        items = page.locator("#change-history .baton-timeline-item")
        expect(items).to_have_count(1)
        expect(items.first.locator(".baton-timeline-badge")).to_have_count(1)
        expect(items.first).to_contain_text("admin")
        expect(items.first.locator("time")).to_contain_text("ago")

    def test_password_change(self):
        page = self.page
        self.visit("/en/admin/password_change/")
        form = page.locator("#password-change-form")
        expect(form.locator("input[type=password]")).to_have_count(3)
        form.locator("#id_old_password").fill("admin")
        form.locator("[data-baton-password-toggle]").first.click()
        expect(form.locator("#id_old_password")).to_have_attribute("type", "text")
        # the errors of Django, in the box: two passwords that differ
        form.locator("#id_new_password1").fill("a-long-password-1")
        form.locator("#id_new_password2").fill("a-long-password-2")
        form.locator("input[type=submit]").click()
        self.wait_baton_ready()
        expect(page.locator("#password-change-form .errornote")).to_be_visible()

    def test_logout(self):
        page = self.page
        page.click("#user-tools button[popovertarget]")
        page.locator("#baton-user-menu").get_by_role("button", name="Log out").click()
        self.wait_baton_ready()
        expect(page.locator("h1")).to_have_text("Logged out")
        expect(page.locator("#baton-sidebar")).to_have_count(0)
        page.get_by_role("link", name="Log in again").click()
        self.wait_baton_ready()
        expect(page.locator("#login-form")).to_be_visible()

    def test_admindocs(self):
        page = self.page
        self.visit("/en/admin/doc/")
        expect(page.locator(".b-doc-card")).to_have_count(5)
        page.locator(".b-doc-card", has_text="Models").click()
        self.wait_baton_ready()
        # the page prints its own title: the empty title area of the shell takes no room
        expect(page.locator(".titles-and-tools")).to_be_hidden()
        expect(page.locator("#content h1").first).to_have_text("Model documentation")

    def test_a_popup_has_no_shell(self):
        page = self.page
        self.visit("/en/admin/news/category/add/?_to_field=id&_popup=1")
        expect(page.locator("#header")).to_have_count(0)
        expect(page.locator("#baton-sidebar")).to_have_count(0)
        expect(page.locator("#footer")).to_have_count(0)
        expect(page.locator("#category_form input[name=_save]")).to_be_visible()
