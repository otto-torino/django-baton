"""The AI tools of the change form (translations, corrections, tag suggestions) and Baton.Modal."""

import json

from django.conf import settings
from django.test import override_settings
from playwright.sync_api import expect

from .utils import FakeAICatalogMixin, PlaywrightTestCase, TEST_AI_MODELS


def answer(page, path, data, requests=None, status=200):
    """Answer the requests to one of Baton's AI views, as the service would."""

    def handle(route):
        if requests is not None:
            requests.append(route.request.post_data_json)
        route.fulfill(status=status, content_type="application/json", body=json.dumps({"data": data, "success": status == 200}))

    page.route(f"**/baton/{path}/", handle)


# the tools show up only with the credentials, which the CI does not have: the tests answer the requests themselves
# fake credentials: a made-up catalog of the service (FakeAICatalogMixin), no request to it
@override_settings(BATON={**settings.BATON, "BATON_CLIENT_ID": "e2e", "BATON_CLIENT_SECRET": "e2e",
                         "AI": {**settings.BATON["AI"], **TEST_AI_MODELS}})
class TestBatonAiTools(FakeAICatalogMixin, PlaywrightTestCase):
    viewport = {"width": 1400, "height": 900}

    def setUp(self):
        super().setUp()
        self.login("/admin/news/news/2/change/")
        self.wait_baton_ready()

    def test_translations_fill_the_empty_languages(self):
        page = self.page
        requests = []
        answer(page, "translate", {"items": [{"id": "id_title", "language": "it", "translation": "Ciao <b>mondo</b>"}]}, requests)
        page.locator("#id_title_it").fill("")
        button = page.locator("ul.object-tools #translate-tool")
        expect(button).to_have_text("Translate")
        button.click()
        expect(page.locator("#id_title_it")).to_have_value("Ciao <b>mondo</b>")
        items = {item["field"]: item for item in requests[0]["items"]}
        self.assertEqual(items["id_title"]["languages"], ["it"])
        self.assertEqual(items["id_title"]["defaultLanguage"], "en")
        self.assertEqual(items["id_title"]["text"], page.locator("#id_title_en").input_value())

    def test_a_correction_shows_the_difference_as_text(self):
        page = self.page
        original = page.locator("#id_title_en").input_value()
        corrected = original + " <img src=x>"
        requests = []
        answer(page, "correct", {"text": corrected}, requests)
        page.locator("#correct-id_title_en").click()
        dialog = page.locator("dialog.baton-modal[open]")
        expect(dialog.locator(".baton-modal-title")).to_have_text("Correction")
        self.assertEqual(requests[0]["language"], "en")
        # the answer is text, never html
        expect(dialog.locator(".baton-ai-diff ins")).to_have_text(" <img src=x>")
        self.assertEqual(dialog.locator("img").count(), 0)
        dialog.locator(".baton-modal-action").click()
        expect(page.locator("#id_title_en")).to_have_value(corrected)
        expect(page.locator("dialog.baton-modal")).to_have_count(0)

    def test_ctrl_click_checks_the_spelling_and_a_correct_text_gets_a_check(self):
        page = self.page
        answer(page, "correct", {"text": page.locator("#id_title_it").input_value() or "x"})
        page.locator("#id_title_it").fill(page.locator("#id_title_it").input_value() or "x")
        page.locator("#id_title_it").click(modifiers=["ControlOrMeta"])
        expect(page.locator("#id_title_it_baton_correct")).to_be_visible()
        expect(page.locator("dialog.baton-modal")).to_have_count(0)

    def test_tag_suggestions_fill_the_filter_horizontal(self):
        page = self.page
        page.wait_for_load_state("load")
        requests = []
        answer(
            page,
            "suggest-tags",
            {
                "existing": [
                    {"id": "1", "label": "Art", "confidence": 0.9},
                    {"id": "2", "label": "Museum", "confidence": 0.3, "preselected": False},
                ],
                "new": [{"label": "Jazz <i>", "confidence": 0.6}],
            },
            requests,
        )
        answer(page, "create-tags", {"tags": [{"id": "99", "label": "Jazz <i>"}]})
        chosen = page.locator("#id_tags_to option")
        before = chosen.evaluate_all("options => options.map((option) => option.value)")
        page.locator("#suggest-tags-tags").click()
        dialog = page.locator("dialog.baton-modal[open]")
        expect(dialog.locator(".baton-modal-title")).to_have_text("Tag suggestions")
        self.assertEqual(requests[0]["field"], "tags")
        self.assertEqual(requests[0]["selected"], before)
        expect(dialog.locator(".baton-ai-confidence")).to_have_text(["90%", "30%", "60%"])
        expect(dialog.locator('input[data-tag-type="existing"][value="2"]')).not_to_be_checked()
        expect(dialog.locator("label", has_text="Jazz <i>")).to_be_visible()
        dialog.locator(".baton-modal-action").click()
        expect(page.locator("dialog.baton-modal")).to_have_count(0)
        expect(page.locator('#id_tags_to option[value="99"]')).to_have_text("Jazz <i>")
        after = chosen.evaluate_all("options => options.map((option) => option.value)")
        self.assertEqual(sorted(after), sorted(set(before) | {"1", "99"}))

    def test_the_modal_api(self):
        page = self.page
        result = page.evaluate(
            """() => {
                const calls = []
                const modal = new Baton.Modal({ title: 'One <b>', content: '<p class="mine">Hi</p>', size: 'sm', actionBtnLabel: 'Go', actionBtnCb: () => calls.push('first') })
                modal.update({ title: 'Two', size: 'xl', actionBtnCb: () => calls.push('second') })
                modal.open()
                modal.element.querySelector('.baton-modal-action').click()
                const state = {
                    calls,
                    open: modal.element.open,
                    title: modal.element.querySelector('.baton-modal-title').textContent,
                    classes: [...modal.element.classList].filter((name) => name.startsWith('baton-modal-')),
                    content: modal.body.querySelector('.mine')?.textContent,
                }
                modal.close()
                state.closed = !modal.isOpen && !modal.element.open
                modal.destroy()
                state.gone = document.querySelectorAll('dialog.baton-modal').length === 0
                return state
            }"""
        )
        self.assertEqual(result["calls"], ["second"])
        self.assertTrue(result["open"])
        self.assertEqual(result["title"], "Two")
        self.assertEqual(result["classes"], ["baton-modal-xl"])
        self.assertEqual(result["content"], "Hi")
        self.assertTrue(result["closed"])
        self.assertTrue(result["gone"])

    def test_escape_closes_the_modal(self):
        page = self.page
        page.evaluate("() => { window.closedWith = null; new Baton.Modal({ title: 'T', content: 'x', onClose: () => { window.closedWith = 'onClose' } }).open() }")
        expect(page.locator("dialog.baton-modal[open]")).to_be_visible()
        page.keyboard.press("Escape")
        expect(page.locator("dialog.baton-modal[open]")).to_have_count(0)
        # the close event of the dialog comes right after
        page.wait_for_function("window.closedWith === 'onClose'")
