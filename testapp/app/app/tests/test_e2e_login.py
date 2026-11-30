from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonLogin(PlaywrightTestCase):
    def test_form(self):
        page = self.page
        page.goto(self.url("/admin/"))

        # the brand and the title, no shell
        # the logo of the theme, one of the two
        expect(page.locator("#site-name img:visible")).to_have_count(1)
        expect(page.locator("#site-name img:visible")).to_have_attribute("alt", "Baton Test App")
        expect(page.locator("h1")).to_have_text("Sign in to Baton Test App")
        expect(page.locator("#baton-sidebar")).to_have_count(0)
        # the password shows and hides
        page.fill("#id_password", "secret")
        page.click("[data-baton-password-toggle]")
        expect(page.locator("#id_password")).to_have_attribute("type", "text")
        page.click("[data-baton-password-toggle]")
        expect(page.locator("#id_password")).to_have_attribute("type", "password")

        expect(page.locator("#id_username")).to_be_visible()
        expect(page.locator("#id_password")).to_be_visible()
        expect(page.locator("input[type=submit]")).to_be_visible()

        page.fill("#id_username", "admin")
        page.fill("#id_password", "admin")
        page.click("input[type=submit]")

        page.wait_for_url("**/en/admin/")
        self.assertTrue(page.url.endswith("/en/admin/"))

    def test_errors(self):
        page = self.page
        page.goto(self.url("/admin/"))
        page.fill("#id_username", "admin")
        page.fill("#id_password", "wrong")
        page.click("input[type=submit]")
        expect(page.locator(".errornote")).to_be_visible()
        expect(page.locator("#id_username")).to_have_value("admin")
