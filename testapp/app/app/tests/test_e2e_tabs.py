from playwright.sync_api import expect

from .utils import PlaywrightTestCase


class TestBatonTabs(PlaywrightTestCase):
    viewport = {"width": 1920, "height": 2080}

    def setUp(self):
        super().setUp()
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()

    def test_tabs(self):
        page = self.page

        # tabs number and labels
        tabs = page.locator(".b-underline-nav .b-tab")
        expect(tabs).to_have_count(6)
        # order-1: the main tab (Dates, the init fieldset) is the second one
        for i, label in enumerate(
            ["Main", "Dates", "Flags", "Attachments", "Videos", "Activities"]
        ):
            self.assertEqual(tabs.nth(i).inner_text().strip(), label)
        # the icons of baton_tab_icons
        expect(tabs.locator("svg")).to_have_count(6)
        expect(tabs.nth(0)).to_have_attribute("aria-selected", "true")

        # activating a tab reveals its fields
        input_date = page.locator("#id_date")
        self.assertFalse(input_date.is_visible())
        tabs.nth(1).click()  # Dates
        expect(input_date).to_be_visible()
        expect(tabs.nth(1)).to_have_attribute("aria-selected", "true")
        # the hash keeps the tab across a reload
        self.assertTrue(page.url.endswith("#main-tab"))

        # tabs navigation
        input_share = page.locator("#id_share")
        description_att = page.locator(".tab-fs-attachments .description")
        self.assertFalse(input_share.is_visible())
        self.assertFalse(description_att.is_visible())

        tabs.nth(2).click()  # Flags
        expect(input_share).to_be_visible()
        self.assertFalse(description_att.is_visible())

        tabs.nth(3).click()  # Attachments
        expect(input_share).to_be_hidden()

        # fieldset description
        expect(description_att).to_be_visible()
        self.assertEqual(
            description_att.inner_text(), "Add as many attachments as you want"
        )

        # tabs groups && inlines
        self.assertTrue(page.locator("#id_attachments_summary_en").is_visible())
        inlines = page.locator(
            "#group-fs-attachments--inline-attachments .inline-related .module"
        ).first
        inline_title = inlines.locator("h2").first
        expect(inline_title).to_be_visible()
        self.assertEqual(inline_title.inner_text(), "Attachments")

        rows = inlines.locator(".dynamic-attachments")
        expect(rows).to_have_count(2)
        add_button = inlines.locator(".add-row a")
        expect(add_button).to_be_visible()
        add_button.click()
        expect(rows).to_have_count(3)

    def test_detect_tab_error(self):
        page = self.page

        tabs = page.locator(".b-underline-nav .b-tab")
        tabs.nth(3).click()  # Attachments

        # fill a field on the extra inline row and save: the incomplete row
        # triggers a validation error, and baton should reopen the tab holding it
        page.locator("#id_attachments-1-caption").fill("test")
        page.click("input[type=submit][name=_continue]")

        self.wait_baton_ready()

        self.assertFalse(page.locator("#id_share").is_visible())
        description_att = page.locator(".tab-fs-attachments .description")
        expect(description_att).to_be_visible()
        self.assertEqual(
            description_att.inner_text(), "Add as many attachments as you want"
        )

    def test_error_summary(self):
        page = self.page

        # an error in the Content tab, one in an inline row of the Attachments tab
        page.click("#tab-fs-content")
        page.locator("#id_title_en").fill("")
        page.locator(".b-underline-nav .b-tab").nth(3).click()  # Attachments
        page.locator("#id_attachments-1-caption").fill("test")
        page.click("input[type=submit][name=_continue]")
        self.wait_baton_ready()

        links = page.locator(".baton-error-summary a")
        expect(links).to_have_count(2)
        expect(links.nth(0)).to_contain_text("Title")
        expect(links.nth(1)).to_contain_text("Attachment 2 · ")

        # each link opens the tab of its field and moves the focus to it
        links.nth(0).click()
        expect(page.locator("#id_title_en")).to_be_visible()
        expect(page.locator("#id_title_en")).to_be_focused()
        links.nth(1).click()
        expect(page.locator("#id_title_en")).to_be_hidden()
        focused = page.evaluate("document.activeElement.id")
        self.assertTrue(focused.startswith("id_attachments-1-"), focused)


class TestBatonTabsFromHash(PlaywrightTestCase):
    viewport = {"width": 1280, "height": 500}

    def test_the_tabs_stay_in_view(self):
        # the panel of the hash has its id: the browser would scroll to it,
        # past the title and the tabs
        page = self.page
        self.login("/admin/news/news/1/change/")
        self.wait_baton_ready()
        page.goto(self.url("/admin/news/news/1/change/#fs-flags"))
        page.wait_for_load_state("load")
        expect(page.locator(".b-underline-nav .b-tab", has_text="Flags")).to_have_attribute("aria-selected", "true")
        page.wait_for_timeout(300)
        self.assertEqual(page.evaluate("window.scrollY"), 0)
        expect(page.locator(".b-underline-nav")).to_be_in_viewport()
