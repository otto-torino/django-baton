from unittest import mock
from urllib.parse import parse_qs, urlparse

from django.contrib.admin.filters import DateFieldListFilter

from baton.admin import ChoicesDropdownFilter
from news.admin import NewsAdmin, TitleFilter

from .utils import PlaywrightTestCase


class DateDropdownFilter(DateFieldListFilter):
    template = "baton/filters/dropdown_filter.html"


class TestBatonClFiltersForm(PlaywrightTestCase):
    def test_dropdown_option_with_multiple_params(self):
        # date filter options set both __gte and __lt: both must reach the url
        list_filter = (("date", DateDropdownFilter),)
        with mock.patch.object(NewsAdmin, "list_filter", list_filter):
            self.login("/admin/news/news/")
            self.page.wait_for_url(lambda url: "/login/" not in url)
            self.wait_baton_ready()
            self.page.click(".changelist-filter-toggler")
            # option 0 is "Any date", option 1 is "Today": choosing it navigates
            self.page.locator("#changelist-filter select[data-baton-dropdown-filter]").select_option(index=1)
            self.page.wait_for_url(lambda url: "date__gte" in url)

            params = parse_qs(urlparse(self.page.url).query)
            self.assertEqual(set(params), {"date__gte", "date__lt"})
            self.assertRegex(params["date__gte"][0], r"^\d{4}-\d{2}-\d{2}$")
            self.assertRegex(params["date__lt"][0], r"^\d{4}-\d{2}-\d{2}$")

    def test_date_range_filter_in_drawer(self):
        # django-admin-rangefilter: its own styles must not break the drawer
        self.login("/admin/news/news/")
        self.page.wait_for_url(lambda url: "/login/" not in url)
        self.wait_baton_ready()
        self.page.wait_for_load_state("load")
        self.page.click(".changelist-filter-toggler")
        drawer = self.page.locator("#changelist-filter")
        # where it ends its slide in, not on the way
        drawer.evaluate("drawer => Promise.all(drawer.getAnimations().map((animation) => animation.finished))")
        field = drawer.locator("#id_date__range__gte")
        # rangefilter may load Django's calendar after the page, by itself
        field.locator("xpath=..").locator(".datetimeshortcuts > button").wait_for()
        today, calendar =field.locator("xpath=..").locator(".datetimeshortcuts > a, .datetimeshortcuts > button").all()

        # the shortcuts beside the field, on its row, not over it
        box, today_box, calendar_box = field.bounding_box(), today.bounding_box(), calendar.bounding_box()
        self.assertLessEqual(box["x"] + box["width"], today_box["x"])
        self.assertLessEqual(today_box["x"] + today_box["width"], calendar_box["x"])
        for shortcut in (today_box, calendar_box):
            self.assertAlmostEqual(shortcut["y"] + shortcut["height"] / 2, box["y"] + box["height"] / 2, delta=2)

        # the empty paragraphs of as_p() take no room
        self.assertEqual(drawer.locator(".admindatefilter p:not(:has(*)):visible").count(), 0)

        # the calendar opens inside the drawer, and fills the field
        calendar.click()
        # Baton places it in the next frame, before it is painted
        self.page.evaluate("() => new Promise((resolve) => requestAnimationFrame(() => resolve()))")
        popup = self.page.locator(".calendarbox:visible")
        popup_box, drawer_box = popup.bounding_box(), drawer.bounding_box()
        self.assertGreaterEqual(popup_box["x"], drawer_box["x"])
        self.assertLessEqual(popup_box["x"] + popup_box["width"], drawer_box["x"] + drawer_box["width"])
        popup.locator(".calendar-shortcuts a").nth(1).click()
        self.assertRegex(field.input_value(), r"^\d{4}-\d{2}-\d{2}$")

    def test_dropdown_default_option_clears_the_filter(self):
        # PR #403: choosing "All" in a dropdown removes its filter, the others stay
        list_filter = (("status", ChoicesDropdownFilter), "category")
        with mock.patch.object(NewsAdmin, "list_filter", list_filter):
            self.login("/admin/news/news/?status__exact=1&o=1")
            self.page.wait_for_url(lambda url: "/login/" not in url)
            self.wait_baton_ready()
            self.page.click(".changelist-filter-toggler")
            self.page.locator("#changelist-filter select[data-baton-dropdown-filter]").select_option(index=0)
            self.page.wait_for_url(lambda url: "status__exact" not in url)
            self.assertEqual(parse_qs(urlparse(self.page.url).query), {"o": ["1"]})

    def test_filters_keep_the_popup(self):
        # issue #312: in the popup of a related lookup, the filters keep _popup and _to_field
        list_filter = (("status", ChoicesDropdownFilter), TitleFilter)
        with mock.patch.object(NewsAdmin, "list_filter", list_filter):
            self.login("/admin/news/news/?_popup=1&_to_field=id")
            self.page.wait_for_url(lambda url: "/login/" not in url)
            self.wait_baton_ready()
            self.page.click(".changelist-filter-toggler")
            self.page.locator("#changelist-filter select[data-baton-dropdown-filter]").select_option(index=1)
            self.page.wait_for_url(lambda url: "status__exact" in url)
            params = parse_qs(urlparse(self.page.url).query)
            self.assertEqual(params["_popup"], ["1"])
            self.assertEqual(params["_to_field"], ["id"])
            # an input filter, sent by its form (the drawer opens again after a filter)
            field = self.page.locator("#changelist-filter input[name='title']")
            field.fill("Glen")
            field.press("Enter")
            self.page.wait_for_url(lambda url: "title=Glen" in url)
            params = parse_qs(urlparse(self.page.url).query)
            self.assertEqual(params["_popup"], ["1"])
            self.assertEqual(params["_to_field"], ["id"])
            self.assertEqual(params["status__exact"], ["1"])

    def test_emptied_text_input_clears_the_filter(self):
        # an input filter sent empty removes its param, the other filters stay
        list_filter = (TitleFilter, ("status", ChoicesDropdownFilter))
        with mock.patch.object(NewsAdmin, "list_filter", list_filter):
            self.login("/admin/news/news/?title=Glen&status__exact=1")
            self.page.wait_for_url(lambda url: "/login/" not in url)
            self.wait_baton_ready()
            self.page.click(".changelist-filter-toggler")
            field = self.page.locator("#changelist-filter input[name='title']")
            field.fill("")
            field.press("Enter")
            self.page.wait_for_url(lambda url: "title=" not in url)
            self.assertEqual(parse_qs(urlparse(self.page.url).query), {"status__exact": ["1"]})
