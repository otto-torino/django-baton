from django.contrib.auth import get_user_model

from .utils import PlaywrightTestCase


def admin_change_path():
    # the fixture users have no fixed primary key: reloaded after the other
    # tests, the admin gets a new one
    return f"/admin/auth/user/{get_user_model().objects.get(username='admin').pk}/change/"


class TestBatonNotify(PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def setUp(self):
        super().setUp()
        self.login()
        self.wait_baton_ready()

    def test_a_toast_for_an_outcome_after_the_page_has_loaded(self):
        page = self.page

        page.evaluate("window.firstToast = Baton.notify('success', 'Order <b>saved</b>')")
        page.evaluate("Baton.notify('error', 'Not saved')")

        toasts = page.locator(".baton-toast-container .baton-toast")
        toasts.first.wait_for(state="visible")
        self.assertEqual(toasts.count(), 2)
        self.assertIn("baton-toast-success", toasts.first.get_attribute("class"))
        # plain text, not markup
        self.assertEqual(toasts.first.locator(".baton-toast-content").inner_text(), "Order <b>saved</b>")
        self.assertIn("baton-toast-danger", toasts.nth(1).get_attribute("class"))

        # the element it returns dismisses it
        page.evaluate("window.firstToast.querySelector('.btn-close').click()")
        page.wait_for_function("document.querySelectorAll('.baton-toast').length === 1")

    def test_success_goes_away_by_itself_warnings_and_errors_stay(self):
        page = self.page

        page.evaluate("Baton.notify('success', 'Order saved')")
        page.evaluate("Baton.notify('warning', 'Stock is low')")
        page.evaluate("Baton.notify('error', 'Not sent')")

        toasts = page.locator(".baton-toast-container .baton-toast")
        toasts.first.wait_for(state="visible")
        self.assertEqual(toasts.count(), 3)

        # shown at the same time: when the success has gone, the others had the same time to go
        page.wait_for_function("document.querySelectorAll('.baton-toast').length === 2")
        self.assertIn("baton-toast-warning", toasts.first.get_attribute("class"))
        self.assertIn("baton-toast-danger", toasts.nth(1).get_attribute("class"))

    def test_toasts_at_the_bottom_right(self):
        page = self.page

        page.evaluate("Baton.notify('error', 'Not sent')")
        toast = page.locator(".baton-toast").first
        toast.wait_for(state="visible")
        # past its entering animation
        page.wait_for_function("document.querySelector('.baton-toast').getAnimations().every((a) => a.playState === 'finished')")

        box = toast.bounding_box()
        viewport = page.viewport_size
        self.assertAlmostEqual(box["x"] + box["width"], viewport["width"], delta=24)
        self.assertAlmostEqual(box["y"] + box["height"], viewport["height"], delta=24)

    def test_toasts_above_the_fixed_submit_row(self):
        page = self.page
        page.goto(self.url(admin_change_path()))
        self.wait_baton_ready()

        page.evaluate("Baton.notify('error', 'Not saved')")
        toast = page.locator(".baton-toast").first
        toast.wait_for(state="visible")
        submit_row = page.locator(".baton-fixed-submit-row .submit-row")

        def assert_above():
            page.wait_for_function("document.querySelector('.baton-toast').getAnimations().every((a) => a.playState === 'finished')")
            self.assertLessEqual(
                toast.bounding_box()["y"] + toast.bounding_box()["height"],
                submit_row.bounding_box()["y"],
            )

        assert_above()
        # at the end of the page the submit row grows over the footer
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_function(
            "parseFloat(getComputedStyle(document.querySelector('.baton-fixed-submit-row .submit-row')).paddingBottom) > 20"
        )
        # past the transition of its padding
        page.wait_for_timeout(300)
        assert_above()
