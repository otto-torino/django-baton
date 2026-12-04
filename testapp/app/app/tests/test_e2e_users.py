from django.contrib.auth import get_user_model
from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonUsers(PlaywrightTestCase):
    """The change form of the users of the testapp (app.User) in tabs; the initial
    of the user in the header."""

    viewport = {"width": 1400, "height": 900}

    def test_the_change_form_of_the_user_in_tabs(self):
        admin = get_user_model().objects.get(username="admin")
        page = self.login(f"/admin/app/user/{admin.pk}/change/")
        self.wait_baton_ready()
        expect(page.locator(".b-underline-nav .b-tab")).to_have_text(["Account", "Personal info", "Permissions", "Important dates", "Activity"])
        # a tab of a template, no fields (baton_fieldset_includes)
        page.locator(".b-underline-nav .b-tab", has_text="Activity").click()
        panel = page.locator("#fs-activity")
        expect(panel.locator(".baton-fieldset-include-bottom")).to_be_visible()
        expect(panel.locator(".b-fieldset-body")).to_have_count(0)
        expect(page.locator("#user-tools > button")).to_have_text("A")
