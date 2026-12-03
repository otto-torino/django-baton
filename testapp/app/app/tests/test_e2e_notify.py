from .utils import PlaywrightTestCase


class TestBatonNotify(PlaywrightTestCase):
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
        self.assertEqual(toasts.nth(1).get_attribute("role"), "alert")
        # after 5 seconds the success has gone, the warning and the error stay
        page.wait_for_function("document.querySelectorAll('.baton-toast').length === 2", timeout=8000)
        self.assertIn("baton-toast-warning", toasts.first.get_attribute("class"))
        self.assertIn("baton-toast-danger", toasts.nth(1).get_attribute("class"))

    def test_not_while_the_pointer_is_on_it(self):
        page = self.page
        page.evaluate("Baton.notify('info', 'Saved', { timeout: 800 })")
        toast = page.locator(".baton-toast").first
        toast.wait_for(state="visible")
        toast.hover()
        page.wait_for_timeout(1500)
        self.assertEqual(page.locator(".baton-toast").count(), 1)
        # the time starts again when the pointer leaves
        page.mouse.move(0, 0)
        page.wait_for_function("document.querySelectorAll('.baton-toast').length === 0", timeout=3000)

    def test_at_the_bottom_right_above_the_fixed_save_bar(self):
        page = self.page
        page.set_viewport_size({"width": 1400, "height": 900})
        page.evaluate("Baton.notify('error', 'Not sent')")
        toast = page.locator(".baton-toast").first
        toast.wait_for(state="visible")
        page.wait_for_function("document.querySelector('.baton-toast').getAnimations().every((a) => a.playState === 'finished')")
        box = toast.bounding_box()
        self.assertAlmostEqual(box["x"] + box["width"], 1400, delta=24)
        self.assertAlmostEqual(box["y"] + box["height"], 900, delta=24)

        # on a change form, above its save bar
        page.goto(self.url("/admin/news/news/1/change/"))
        self.wait_baton_ready()
        page.evaluate("Baton.notify('error', 'Not saved')")
        toast = page.locator(".baton-toast").first
        toast.wait_for(state="visible")
        page.wait_for_function("document.querySelector('.baton-toast').getAnimations().every((a) => a.playState === 'finished')")
        bar = page.locator(".baton-submit-bar.is-fixed")
        self.assertLessEqual(toast.bounding_box()["y"] + toast.bounding_box()["height"], bar.bounding_box()["y"])
