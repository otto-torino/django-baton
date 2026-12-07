"""The unsaved changes of a change form for the scripts of a project:
Baton.changeForm.hasUnsavedChanges() and Baton.changeForm.leave(url)."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import override_settings
from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonUnsavedChanges(PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def open_form(self):
        # a user: a form of plain fields, its first tab the account
        path = f"/admin/app/user/{get_user_model().objects.get(username='admin').pk}/change/"
        page = self.login(path)
        # the form, not the login page (ready too) before its redirect
        page.wait_for_url(f"**{path}")
        self.wait_baton_ready()
        page.wait_for_load_state("load")
        return page

    def edit(self, page):
        # a click first: the browser warns only on a page the user acted on
        field = page.locator("#id_username")
        field.click()
        field.fill(field.input_value() + "-modificato")

    def dialogs(self, page):
        # the warnings of the browser before leaving, accepted
        seen = []

        def accept(dialog):
            seen.append(dialog.type)
            dialog.accept()

        page.on("dialog", accept)
        return seen

    def test_the_unsaved_changes_of_the_form(self):
        # whatever CONFIRM_UNSAVED_CHANGES (False in the testapp)
        page = self.open_form()
        field = page.locator("#id_username")
        initial = field.input_value()

        self.assertFalse(page.evaluate("Baton.changeForm.hasUnsavedChanges()"))
        self.edit(page)
        self.assertTrue(page.evaluate("Baton.changeForm.hasUnsavedChanges()"))
        expect(page.locator(".baton-unsaved")).to_be_visible()
        # back as it was: no changes again
        field.fill(initial)
        self.assertFalse(page.evaluate("Baton.changeForm.hasUnsavedChanges()"))

    @override_settings(BATON={**settings.BATON, "CONFIRM_UNSAVED_CHANGES": True})
    def test_a_link_of_its_own_and_the_warning_of_the_browser(self):
        page = self.open_form()
        dialogs = self.dialogs(page)
        self.edit(page)

        with page.expect_navigation():
            page.evaluate("window.location.assign('/admin/app/user/')")

        self.assertEqual(dialogs, ["beforeunload"])

    @override_settings(BATON={**settings.BATON, "CONFIRM_UNSAVED_CHANGES": True})
    def test_leave_without_the_warning_of_the_browser(self):
        page = self.open_form()
        dialogs = self.dialogs(page)
        self.edit(page)

        with page.expect_navigation():
            page.evaluate("Baton.changeForm.leave('/admin/app/user/')")

        self.assertEqual(dialogs, [])
        self.assertTrue(page.url.endswith("/admin/app/user/"))
