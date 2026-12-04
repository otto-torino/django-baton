from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonCollapseEntry(PlaywrightTestCase):
    def test_compact_rows_and_keyboard_toggle(self):
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        self.open_tab(4)
        row = self.page.locator("#videos-0")
        expect(row.locator(".baton-inline-name")).not_to_be_empty()
        button = row.locator(".baton-inline-main")
        expect(button).to_have_attribute("aria-expanded", "true")
        button.focus()
        self.page.keyboard.press("Space")
        expect(row.locator("fieldset").first).to_be_hidden()
        expect(button).to_have_attribute("aria-expanded", "false")
        self.page.keyboard.press("Enter")
        expect(row.locator("fieldset").first).to_be_visible()

    def test_deletion_can_be_undone_before_saving(self):
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        self.open_tab(4)
        row = self.page.locator("#videos-0")
        row.locator(".baton-inline-menu").click()
        row.get_by_role("menuitem", name="Delete", exact=True).click()
        expect(row.locator('[name$="-DELETE"]')).to_be_checked()
        expect(row.locator("fieldset").first).to_be_hidden()
        row.locator(".baton-inline-menu").click()
        row.get_by_role("menuitem", name="Undo deletion", exact=True).click()
        expect(row.locator('[name$="-DELETE"]')).not_to_be_checked()

    def test_new_rows_use_the_native_removal_and_management_count(self):
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        self.open_tab(4)
        group = self.page.locator("#videos-group")
        total = self.page.locator("#id_videos-TOTAL_FORMS")
        before = int(total.input_value())
        group.locator(".add-row a").click()
        expect(total).to_have_value(str(before + 1))
        row = group.locator(".baton-stacked-row").last
        expect(row.locator("fieldset").first).to_be_visible()
        row.locator(".baton-inline-menu").click()
        row.get_by_role("menuitem", name="Delete", exact=True).click()
        expect(total).to_have_value(str(before))
        expect(group.locator(".baton-stacked-row")).to_have_count(before)

    def test_the_extra_rows_have_the_menu_instead_of_the_remove_button(self):
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        self.open_tab(4)
        row = self.page.locator("#videos-1")
        expect(row.locator(".baton-inline-menu")).to_be_visible()
        expect(row.locator(".inline-deletelink")).to_be_hidden()

    def test_invalid_rows_reopen_after_submission(self):
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        self.open_tab(4)
        self.page.locator("#id_videos-1-code").fill("incomplete new video")
        self.page.locator('input[type="submit"][name="_continue"]').click()
        self.wait_baton_ready()
        expect(self.page.locator("#videos-1 fieldset").first).to_be_visible()
        expect(self.page.locator("#videos-1 .errorlist")).to_be_visible()

    def test_tabular_inlines_keep_their_table(self):
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        self.open_tab(3)
        group = self.page.locator("#attachments-group")
        expect(group.locator("table")).to_be_visible()
        expect(group.locator(".baton-stacked-row")).to_have_count(0)

    def open_tab(self, index: int) -> None:
        self.page.locator(".b-underline-nav .b-tab").nth(index).click()

    def test_existing_entries_are_collapsed_and_new_ones_open(self):
        # news 2 has two activities, the inline has collapse-entry and expand-first
        self.login("/admin/news/news/2/change/")
        self.wait_baton_ready()
        self.open_tab(5)  # Activities
        prefix = "#news-activity-content_type-object_id"

        expect(self.page.locator(f"{prefix}-0 > fieldset").first).to_be_visible()
        expect(self.page.locator(f"{prefix}-1 > fieldset").first).to_be_hidden()
        expect(self.page.locator(f"{prefix}-2 > fieldset").first).to_be_visible()

    def test_without_collapse_entry_the_saved_entries_are_open(self):
        # news 1 has a saved video, the inline has no classes
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        self.open_tab(4)  # Videos

        row = self.page.locator("#videos-0")
        expect(row.locator("fieldset").first).to_be_visible()
        # it closes and opens as the others
        row.locator(".baton-inline-toggle").click()
        expect(row.locator("fieldset").first).to_be_hidden()

    def test_the_new_first_entry_of_expand_first_stays_open(self):
        self.login("/admin/news/news/add/")
        self.wait_baton_ready()
        self.open_tab(5)  # Activities

        prefix = "#news-activity-content_type-object_id"
        expect(self.page.locator(f"{prefix}-0 > fieldset").first).to_be_visible()

    def test_the_entry_added_with_the_button_is_open(self):
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        self.open_tab(4)  # Videos

        self.page.locator("#videos-group .add-row a").click()

        expect(self.page.locator("#videos-2 > fieldset").first).to_be_visible()
        # the existing video and the extra form keep their state
        expect(self.page.locator("#videos-0 > fieldset").first).to_be_visible()
        expect(self.page.locator("#videos-1 > fieldset").first).to_be_visible()

    def test_the_summary_reads_a_value_of_json(self):
        # a textarea of the row holding JSON, as the map widgets write it
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        self.open_tab(4)
        row = self.page.locator("#videos-0")
        summary = row.locator(".baton-inline-summary")
        textarea = self.page.evaluate("""() => {
            const textarea = document.createElement('textarea')
            textarea.name = 'videos-0-shape'
            document.querySelector('#videos-0 fieldset').append(textarea)
            return true
        }""")
        self.assertTrue(textarea)
        field = row.locator("textarea[name='videos-0-shape']")
        # a list: how many elements
        field.fill('[{"lat": 44.953015345, "lng": 6.952414512}, {"lat": 44.953956826, "lng": 6.952714920}]')
        expect(summary).to_contain_text("2 elements")
        self.assertNotIn("[", summary.text_content())
        # an object: its plain values, the numbers rounded
        field.fill('{"lat": 44.953015345236, "lng": 6.952414512634, "extra": {"skip": 1}}')
        expect(summary).to_contain_text("lat: 44.95302; lng: 6.95241")
        self.assertNotIn("skip", summary.text_content())

    def test_a_color_is_a_dot(self):
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        self.open_tab(4)
        row = self.page.locator("#videos-0")
        self.page.evaluate("""() => {
            const input = document.createElement('input')
            input.type = 'text'
            input.name = 'videos-0-color'
            document.querySelector('#videos-0 fieldset').append(input)
        }""")
        row.locator("input[name='videos-0-color']").fill("#FF1897")
        dot = row.locator(".baton-inline-summary .baton-inline-swatch")
        expect(dot).to_have_attribute("aria-label", "#FF1897")
        self.assertEqual(dot.evaluate("e => getComputedStyle(e).backgroundColor"), "rgb(255, 24, 151)")
        text = row.locator(".baton-inline-summary").text_content()
        self.assertNotIn("#FF1897", text)
        # the parts apart by a space, no dots between them
        self.assertNotIn("·", text)
        # not the name of the row
        self.assertNotIn("#FF1897", row.locator(".baton-inline-name").text_content())
