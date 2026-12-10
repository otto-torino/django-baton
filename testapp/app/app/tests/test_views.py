import json

from baton.views import GetAppListJsonView
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class TestBatonViews(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            "user", email="user@otto.to.it", password="user"
        )
        self.staff = User.objects.create_user(
            "staff", email="staff@otto.to.it", password="staff", is_staff=True
        )
        self.staff_inactive = User.objects.create_user(
            "staff_inactive",
            email="staff_inactive@otto.to.it",
            password="staff_inactive",
            is_active=False,
        )
        self.admin = User.objects.create_user(
            "admin",
            email="admin@otto.to.it",
            password="admin",
            is_staff=True,
            is_superuser=True,
        )

    def test_call_view_anonymous(self):
        response = self.client.get(reverse("baton-app-list-json"), follow=True)
        self.assertRedirects(response, "/en/admin/login/?next=/baton/app-list-json/")
        response = self.client.post(reverse("baton-app-list-json"), follow=False)
        self.assertRedirects(response, "/en/admin/login/?next=/baton/app-list-json/")

    def test_call_view_user_not_staff(self):
        self.client.login(username="user", password="user")
        response = self.client.get(reverse("baton-app-list-json"), follow=True)
        self.assertRedirects(response, "/en/admin/login/?next=/baton/app-list-json/")
        response = self.client.post(reverse("baton-app-list-json"), follow=False)
        self.assertRedirects(response, "/en/admin/login/?next=/baton/app-list-json/")

    def test_call_view_user_staff_inactive(self):
        self.client.login(username="staff_inactive", password="staff_inactive")
        response = self.client.get(reverse("baton-app-list-json"), follow=True)
        self.assertRedirects(response, "/en/admin/login/?next=/baton/app-list-json/")
        response = self.client.post(reverse("baton-app-list-json"), follow=False)
        self.assertRedirects(response, "/en/admin/login/?next=/baton/app-list-json/")

    def test_call_view_user_superuser(self):
        self.client.login(username="admin", password="admin")
        response = self.client.get(reverse("baton-app-list-json"))
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(len(data), 3)
        self.assertEqual(data[0].get("type"), "title")
        self.assertEqual(data[0].get("label"), "System")
        self.assertEqual(data[0].get("defaultOpen"), True)
        # no labels: the names of the models (the users of the testapp, the groups of
        # Django, the history of Baton, for the superusers, and its themes)
        system = data[0].get("children")
        self.assertEqual([voice.get("label") for voice in system], ["Users", "Groups", "History", "Admin themes"])
        self.assertEqual(data[1].get("label"), "News")
        self.assertEqual(data[1].get("children")[0].get("label"), "Categories")
        self.assertEqual(data[1].get("children")[1].get("label"), "Articles")
        self.assertEqual(data[2].get("label"), "Tools")
        self.assertEqual(data[2].get("children")[1].get("label"), "Google search")

        with self.settings(BATON={}):  # dft menu
            response = self.client.get(reverse("baton-app-list-json"))
            self.assertEqual(response.status_code, 200)
            data = json.loads(response.content)
            self.assertEqual([voice.get("label") for voice in data], ["Accounts", "Authentication and Authorization", "Baton", "News"])
            self.assertEqual(data[0].get("type"), "app")
            self.assertEqual([voice.get("label") for voice in data[0].get("children")], ["Users"])
            self.assertEqual([voice.get("label") for voice in data[1].get("children")], ["Groups"])

    def test_call_view_user_staff(self):
        self.client.login(username="staff", password="staff")
        response = self.client.get(reverse("baton-app-list-json"))
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(len(data), 1)  # no permissions, see only free no perms voice
        self.assertEqual(data[0].get("type"), "title")
        self.assertEqual(data[0].get("label"), "Tools")

        p = Permission.objects.filter(codename="change_user")[0]
        self.staff.user_permissions.add(p)
        response = self.client.get(reverse("baton-app-list-json"))
        data = json.loads(response.content)
        self.assertEqual(len(data), 2)  # System, with the users only, and Tools
        self.assertEqual([voice.get("label") for voice in data[0].get("children")], ["Users"])

    def test_generate_image_view_disabled(self):
        self.client.login(username="admin", password="admin")
        baton = {**settings.BATON, "AI": {"ENABLE_IMAGE_GENERATION": False}}
        with self.settings(BATON=baton):
            response = self.client.post(
                reverse("baton-generate-image"),
                json.dumps({"prompt": "a cat", "format": 1}),
                content_type="application/json",
            )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(json.loads(response.content)["success"], False)

    def test_ai_views_need_a_staff_member(self):
        for name in ("baton-summarize", "baton-vision", "baton-generate-image", "baton-correct"):
            url = reverse(name)
            for user in (None, "user"):
                self.client.logout()
                if user:
                    self.client.login(username=user, password=user)
                response = self.client.post(url, "{}", content_type="application/json")
                self.assertRedirects(
                    response, f"/en/admin/login/?next={url}", fetch_redirect_response=False
                )


class TestBatonSortable(TestCase):
    """The changelist of the categories, ordered by dragging (BatonSortableMixin)."""

    def setUp(self):
        from django.utils import translation
        from news.models import Category

        # the admin is under the language prefix: the URLs without a request take
        # LANGUAGE_CODE, which is not one of the languages
        translation.activate("en")
        self.addCleanup(translation.deactivate)
        self.Category = Category
        self.admin = User.objects.create_user(
            "admin", password="admin", is_staff=True, is_superuser=True
        )
        self.client.login(username="admin", password="admin")
        self.url = reverse("admin:news_category_baton_reorder")
        self.a, self.b, self.c, self.d = (
            Category.objects.create(name=name, position=i)
            for i, name in enumerate("abcd", start=1)
        )

    def names(self):
        return "".join(self.Category.objects.values_list("name", flat=True))

    def reorder(self, *objects):
        return self.client.post(
            self.url,
            json.dumps({"order": [obj.pk for obj in objects]}),
            content_type="application/json",
        )

    def test_reorder_all(self):
        response = self.reorder(self.c, self.a, self.d, self.b)
        self.assertEqual(response.json(), {"ok": True})
        self.assertEqual(self.names(), "cadb")
        self.assertEqual(
            list(self.Category.objects.values_list("position", flat=True)), [1, 2, 3, 4]
        )

    def test_reorder_subset_keeps_the_other_rows(self):
        # a filtered list or a page: b and d swap their places, a and c stay
        self.reorder(self.d, self.b)
        self.assertEqual(self.names(), "adcb")

    def test_duplicated_positions_are_renumbered(self):
        self.Category.objects.update(position=1)
        self.reorder(self.b, self.a)
        self.assertEqual(self.names(), "bacd")
        self.assertEqual(
            list(self.Category.objects.values_list("position", flat=True)), [1, 2, 3, 4]
        )

    def test_invalid_orders(self):
        for body in ("nope", '{"order": "1"}', '{"order": []}', '{"other": [1]}'):
            with self.subTest(body=body):
                response = self.client.post(self.url, body, content_type="application/json")
                self.assertEqual(response.status_code, 400)
        self.assertEqual(self.reorder(self.a, self.a).status_code, 400)
        response = self.client.post(
            self.url, json.dumps({"order": [self.a.pk, 999]}), content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.names(), "abcd")

    def test_only_post(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_permission(self):
        staff = User.objects.create_user("staff", password="staff", is_staff=True)
        staff.user_permissions.add(Permission.objects.get(codename="view_category"))
        self.client.login(username="staff", password="staff")
        self.assertEqual(self.reorder(self.b, self.a).status_code, 403)
        self.assertEqual(self.names(), "abcd")

    def test_changelist_config(self):
        changelist = reverse("admin:news_category_changelist")
        response = self.client.get(changelist)
        config = json.loads(
            response.content.decode().split('id="baton-sortable" type="application/json">')[1]
            .split("</script>")[0]
        )
        self.assertEqual(config["url"], self.url)
        self.assertTrue(config["ordered"])
        self.assertTrue(config["can_change"])
        self.assertContains(response, 'class="baton-cl-sort-handle" data-pk="%d"' % self.a.pk)
        self.assertNotContains(response, 'name="form-0-position"')
        # ordered by name, then descending by position: no dragging
        for order in ("1", "-2"):
            with self.subTest(order=order):
                response = self.client.get(changelist, {"o": order})
                self.assertContains(response, '"ordered": false')
        response = self.client.get(changelist, {"o": "2"})
        self.assertContains(response, '"ordered": true')

    def test_position_is_read_only_and_new_objects_go_last(self):
        response = self.client.get(reverse("admin:news_category_add"))
        self.assertNotContains(response, 'name="position"')
        self.client.post(reverse("admin:news_category_add"), {"name": "e"})
        self.assertEqual(self.Category.objects.get(name="e").position, 5)
        self.assertEqual(self.names(), "abcde")


class TestBatonObjectSwitch(TestCase):
    """The objects of a model for the switch in the breadcrumbs (ObjectSwitchView)."""

    def setUp(self):
        from news.models import Category

        self.categories = [Category.objects.create(name=name, position=index) for index, name in enumerate(("Music", "Sports", "Culture"))]
        self.superuser = User.objects.create_superuser("super", "super@otto.to.it", "super")
        self.staff = User.objects.create_user("staff", "staff@otto.to.it", "staff", is_staff=True)
        self.url = reverse("baton-object-switch")

    def items(self, **params):
        response = self.client.get(self.url, {"app": "news", "model": "category", **params})
        return response.status_code, json.loads(response.content)["items"]

    def test_the_objects_and_the_search(self):
        self.client.login(username="super", password="super")
        status, items = self.items()
        self.assertEqual(status, 200)
        # in the order of the admin, with the url of their change form
        self.assertEqual([item["label"] for item in items], ["Music", "Sports", "Culture"])
        self.assertTrue(items[0]["url"].endswith(f"/admin/news/category/{self.categories[0].pk}/change/"))
        # the search fields of the admin
        status, items = self.items(q="spo")
        self.assertEqual([item["label"] for item in items], ["Sports"])

    def test_only_who_may_see_them(self):
        # staff without the permission to view the categories
        self.client.login(username="staff", password="staff")
        self.assertEqual(self.items()[0], 403)
        # not staff: to the login
        self.client.logout()
        self.assertEqual(self.client.get(self.url, {"app": "news", "model": "category"}).status_code, 302)

    def test_an_unknown_model(self):
        self.client.login(username="super", password="super")
        self.assertEqual(self.items(model="nothing")[0], 404)


class TestBatonBooleans(TestCase):
    """Django's images of the boolean values as Lucide icons (baton_list.baton_booleans)."""

    def test_the_list_of_the_users(self):
        User.objects.create_superuser("super", "super@otto.to.it", "super")
        self.client.login(username="super", password="super")
        response = self.client.get("/admin/app/user/", follow=True)
        # is_staff: a check, with its label for the screen readers, no image
        self.assertContains(response, 'class="b-icon baton-boolean baton-boolean-yes" viewBox="0 0 24 24" role="img" aria-label="Yes"')
        self.assertNotContains(response, "icon-yes.svg")


class TestBatonHistory(TestCase):
    """The history of every action of the admin (baton.History, BatonLogEntryAdmin), for the superusers."""

    def setUp(self):
        from django.contrib.admin.models import ADDITION, CHANGE, LogEntry
        from django.contrib.contenttypes.models import ContentType

        self.superuser = User.objects.create_superuser("super", "super@otto.to.it", "super")
        self.staff = User.objects.create_user("staff", "staff@otto.to.it", "staff", is_staff=True)
        # even with every permission on the log, a staff user who is not a superuser does not see it
        self.staff.user_permissions.set(Permission.objects.filter(content_type__app_label__in=("admin", "baton")))
        user_type = ContentType.objects.get_for_model(User)
        LogEntry.objects.create(user=self.superuser, content_type=user_type, object_id=str(self.staff.pk),
                                object_repr="staff", action_flag=ADDITION, change_message="[]")
        LogEntry.objects.create(user=self.staff, content_type=user_type, object_id=str(self.staff.pk),
                                object_repr="staff", action_flag=CHANGE,
                                change_message='[{"changed": {"fields": ["Email address"]}}, {"added": {}}]')
        # another model: its filter shows only with two
        from django.contrib.auth.models import Group
        group = Group.objects.create(name="editors")
        LogEntry.objects.create(user=self.superuser, content_type=ContentType.objects.get_for_model(Group),
                                object_id=str(group.pk), object_repr="editors", action_flag=ADDITION, change_message="[]")
        self.url = "/admin/baton/history/"

    def test_superuser_sees_every_action(self):
        self.client.login(username="super", password="super")
        response = self.client.get(self.url, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["cl"].result_count, 3)
        # filters: by action, by user, by model, by date
        titles = [str(spec.title) for spec in response.context["cl"].filter_specs]
        self.assertEqual(titles, ["Action", "User", "App", "Model", "Date/time"])
        # the details: a line for each change, with no full stops
        self.assertContains(response, '<span class="block">Changed Email address</span><span class="block">Added</span>')
        # counted as actions
        self.assertContains(response, "3 actions")
        # read only: no add, no actions
        self.assertNotContains(response, "/admin/baton/history/add/")
        self.assertNotContains(response, 'name="action"')

    def test_filter_by_user(self):
        self.client.login(username="super", password="super")
        response = self.client.get(self.url, {"user__id__exact": self.staff.pk}, follow=True)
        self.assertEqual(response.context["cl"].result_count, 1)

    def test_filter_by_app(self):
        self.client.login(username="super", password="super")
        self.assertEqual(self.client.get(self.url, {"app": "app"}, follow=True).context["cl"].result_count, 2)
        self.assertEqual(self.client.get(self.url, {"app": "auth"}, follow=True).context["cl"].result_count, 1)

    def test_buttons_of_an_app_and_of_a_model(self):
        from django.contrib.contenttypes.models import ContentType

        user_type = ContentType.objects.get_for_model(User)
        self.client.login(username="super", password="super")
        response = self.client.get("/admin/app/user/", follow=True)
        self.assertContains(response, f'href="/en/admin/baton/history/?content_type__id__exact={user_type.pk}"')
        response = self.client.get("/admin/app/", follow=True)
        self.assertContains(response, 'href="/en/admin/baton/history/?app=app"')
        # not on the history itself
        self.assertNotContains(self.client.get(self.url, follow=True), 'class="historylink"')
        # nor for the others
        self.staff.is_superuser = False
        self.staff.save()
        self.staff.user_permissions.add(*Permission.objects.filter(codename__in=("view_user",)))
        self.client.login(username="staff", password="staff")
        self.assertNotContains(self.client.get("/admin/app/user/", follow=True), 'class="historylink"')

    def test_staff_cannot_see_it(self):
        self.client.login(username="staff", password="staff")
        response = self.client.get(self.url, follow=True)
        self.assertEqual(response.status_code, 403)

    def test_dashboard(self):
        self.client.login(username="super", password="super")
        response = self.client.get("/admin/", follow=True)
        self.assertContains(response, "All actions")
        self.assertContains(response, 'class="baton-log-all"')
        self.client.login(username="staff", password="staff")
        response = self.client.get("/admin/", follow=True)
        self.assertContains(response, "My actions")
        self.assertNotContains(response, 'class="baton-log-all"')


class TestBatonDeletedObjects(TestCase):
    """What a deletion takes with it (baton/deletion.py, admin/delete_confirmation.html)."""

    def setUp(self):
        import datetime

        from news.models import Attachment, Category, News, Tag

        User.objects.create_superuser("super", "super@otto.to.it", "super")
        self.client.login(username="super", password="super")
        category = Category.objects.create(name="Music")
        self.news = News.objects.create(category=category, date=datetime.date(2026, 1, 1), title="Glen Hansard")
        self.tag = Tag.objects.create(name="Folk")
        self.lonely = Tag.objects.create(name="Jazz")
        self.news.tags.add(self.tag)
        Attachment.objects.create(news=self.news, file="news/img/logo.png", caption="Logo")

    def test_many_to_many_rows_show_the_other_object(self):
        response = self.client.get(f"/admin/news/tag/{self.tag.pk}/delete/", follow=True)
        # the row joining the tag to the article: the article, as a link; not "News_tags object (1)"
        self.assertContains(response, f'Link to article: <a href="/en/admin/news/news/{self.news.pk}/change/">Glen Hansard</a>')
        self.assertNotContains(response, "News_tags object")
        self.assertContains(response, "Links between articles and tags")
        # the tag itself is the title, not an item of the list
        self.assertNotContains(response, f'Tag: <a href="/en/admin/news/tag/{self.tag.pk}/change/">')

    def test_inline_objects(self):
        response = self.client.get(f"/admin/news/news/{self.news.pk}/delete/", follow=True)
        self.assertContains(response, "<li>Attachment: ")
        self.assertContains(response, f'Link to tag: <a href="/en/admin/news/tag/{self.tag.pk}/change/">Folk</a>')

    def test_nothing_related(self):
        response = self.client.get(f"/admin/news/tag/{self.lonely.pk}/delete/", follow=True)
        self.assertContains(response, "No related items will be deleted.")
        self.assertNotContains(response, 'id="deleted-objects"')


class TestBatonInputFilter(TestCase):
    """The form of an InputFilter keeps the other params of the page, as hidden fields."""

    def setUp(self):
        User.objects.create_superuser("super", "super@otto.to.it", "super")
        self.client.login(username="super", password="super")

    def test_hidden_fields(self):
        response = self.client.get(
            "/admin/news/news/", {"status__in": "1", "o": "1", "_popup": "1", "_to_field": "id"}, follow=True
        )
        self.assertEqual(response.status_code, 200)
        # one hidden field per value, not the list of the values ("['1']")
        self.assertContains(response, '<input type="hidden" name="status__in" value="1">', html=False)
        self.assertNotContains(response, "[&#x27;1&#x27;]")
        # the search, the order, the popup of a related lookup
        self.assertContains(response, '<input type="hidden" name="o" value="1">', html=False)
        self.assertContains(response, '<input type="hidden" name="_popup" value="1">', html=False)
        self.assertContains(response, '<input type="hidden" name="_to_field" value="id">', html=False)


# the tabs of a project, in an order of its own: the apps last
EXAMPLE_TAB = {
    "label": "Overview",
    "icon": "chart-line",
    "template": "dashboard/example.html",
    "context": {"message": "From the context of the tab"},
}
AI_TAB = {"label": "AI", "icon": "sparkles", "template": "dashboard/ai.html", "lazy": True}
APPS_TAB = {"label": "Applications", "icon": "layout-grid", "apps": True}
WITHOUT_TABS = {**settings.BATON, "BATON_CLIENT_ID": None, "BATON_CLIENT_SECRET": None, "DASHBOARD_TABS": None}
WITH_TABS = {**WITHOUT_TABS, "DASHBOARD_TABS": [EXAMPLE_TAB, AI_TAB, APPS_TAB]}


def only_superusers(request):
    """The "visible" of a tab in the tests: by its dotted path."""
    return request.user.is_superuser


class TestBatonDashboardTabs(TestCase):
    """The tabs of the dashboard, as the project declares them (baton/dashboard.py)."""

    def setUp(self):
        User.objects.create_user("staff", email="staff@otto.to.it", password="staff", is_staff=True)
        User.objects.create_user("user", email="user@otto.to.it", password="user")

    def test_the_tabs_of_the_project(self):
        User.objects.create_superuser("super", "super@otto.to.it", "super")
        self.client.login(username="super", password="super")
        with self.settings(BATON=WITH_TABS):
            response = self.client.get("/admin/", follow=True)
            self.assertContains(response, 'role="tablist"')
            labels = [tab.split("</span>")[0] for tab in response.content.decode().split('role="tab"')[1:]]
            self.assertEqual([label.rsplit(">", 1)[-1] for label in labels], ["Overview", "AI", "Applications"])
            # the template of the tab, with the variables of the tab
            self.assertContains(response, "From the context of the tab")
            # the lazy one is loaded when it opens
            self.assertContains(response, f'data-baton-src="{reverse("baton-dashboard-tab", args=[1])}"')
            self.assertNotContains(response, "ai-dashboard-example-title")
            # the apps where the project puts them
            self.assertContains(response, "b-app-card")
            # the index of an app keeps its apps, without tabs
            response = self.client.get("/admin/news/", follow=True)
            self.assertNotContains(response, "baton-dashboard-tabs")
        with self.settings(BATON=WITHOUT_TABS):
            response = self.client.get("/admin/", follow=True)
            self.assertNotContains(response, "baton-dashboard-tabs")
            self.assertContains(response, "b-app-card")

    def test_without_a_tab_of_the_apps_no_apps(self):
        # a tab alone: no bar; the apps are in the sidebar
        self.client.login(username="staff", password="staff")
        with self.settings(BATON={**WITHOUT_TABS, "DASHBOARD_TABS": [EXAMPLE_TAB]}):
            response = self.client.get("/admin/", follow=True)
            self.assertContains(response, "baton-dashboard-tabs")
            self.assertNotContains(response, 'role="tablist"')
            self.assertContains(response, 'data-baton-controller="dashboard"')
            self.assertContains(response, "From the context of the tab")
            self.assertNotContains(response, "b-app-card")

    def test_a_lazy_tab(self):
        url = reverse("baton-dashboard-tab", args=[1])
        with self.settings(BATON=WITH_TABS):
            # only for the staff
            self.assertRedirects(self.client.get(url), f"/en/admin/login/?next={url}")
            self.client.login(username="user", password="user")
            self.assertRedirects(self.client.get(url), f"/en/admin/login/?next={url}")
            self.client.login(username="staff", password="staff")
            response = self.client.get(url)
            # its template, with the context of the request; without credentials no stats
            self.assertContains(response, 'id="ai-dashboard-example-title"')
            self.assertContains(response, "staff")
            self.assertNotContains(response, "baton-ai-stats")
            # a tab in the page, or none: nothing to load
            for index in (0, 2, 3):
                self.assertEqual(self.client.get(reverse("baton-dashboard-tab", args=[index])).status_code, 404)

    def test_a_tab_for_some_users(self):
        tabs = [
            {**EXAMPLE_TAB, "perms": ["news.view_news"]},
            {**AI_TAB, "visible": "app.tests.test_views.only_superusers"},
            APPS_TAB,
        ]
        url = reverse("baton-dashboard-tab", args=[1])
        User.objects.create_superuser("super", "super@otto.to.it", "super")
        with self.settings(BATON={**WITHOUT_TABS, "DASHBOARD_TABS": tabs}):
            self.client.login(username="super", password="super")
            response = self.client.get("/admin/", follow=True)
            self.assertContains(response, 'id="tab-dashboard-overview"')
            self.assertContains(response, 'id="tab-dashboard-ai"')
            self.assertEqual(self.client.get(url).status_code, 200)
            # the staff without the permission: the apps alone, the lazy tab not even by its address
            self.client.login(username="staff", password="staff")
            response = self.client.get("/admin/", follow=True)
            self.assertContains(response, "baton-dashboard-tabs")
            self.assertContains(response, 'id="dashboard-applications"')
            self.assertNotContains(response, 'role="tablist"')
            self.assertNotContains(response, "From the context of the tab")
            self.assertNotContains(response, "data-baton-src")
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_a_user_who_may_see_no_tab_gets_the_apps(self):
        self.client.login(username="staff", password="staff")
        tabs = [{**EXAMPLE_TAB, "perms": ["news.view_news"]}]
        with self.settings(BATON={**WITHOUT_TABS, "DASHBOARD_TABS": tabs}):
            response = self.client.get("/admin/", follow=True)
            self.assertNotContains(response, "baton-dashboard-tabs")
            self.assertNotContains(response, "From the context of the tab")

    def test_a_lazy_tab_has_its_variables(self):
        tabs = [{**EXAMPLE_TAB, "lazy": True}]
        self.client.login(username="staff", password="staff")
        with self.settings(BATON={**WITHOUT_TABS, "DASHBOARD_TABS": tabs}):
            response = self.client.get(reverse("baton-dashboard-tab", args=[0]))
            self.assertContains(response, "From the context of the tab")


class TestBatonQuickAdd(TestCase):
    """The "Add …" shortcuts of the dashboard: the models the user added to lately."""

    def setUp(self):
        from django.contrib.admin.models import ADDITION, LogEntry
        from django.contrib.contenttypes.models import ContentType
        from news.models import Category, Tag

        self.staff = User.objects.create_user("staff", "staff@otto.to.it", "staff", is_staff=True)
        self.staff.user_permissions.set(Permission.objects.filter(codename__in=(
            "add_category", "view_category", "view_tag", "add_group", "view_group")))
        add = lambda model, pk: LogEntry.objects.create(  # noqa: E731
            user=self.staff, content_type=ContentType.objects.get_for_model(model), object_id=str(pk),
            object_repr=str(pk), action_flag=ADDITION, change_message="[]")
        from django.contrib.auth.models import Group
        add(Group, 1)
        add(Tag, 1)  # no longer allowed to add tags
        add(Category, 1)
        add(Category, 2)  # the same model once
        self.client.login(username="staff", password="staff")

    def test_the_models_added_to_lately(self):
        response = self.client.get("/admin/", follow=True)
        import re

        chips = re.findall(r'class="b-chip baton-quick-add" href="([^"]+)"', response.content.decode())
        # the most recent first, each model once, only where the user may still add
        self.assertEqual(chips, ["/en/admin/news/category/add/", "/en/admin/auth/group/add/"])
        self.assertNotIn("/tag/add/", response.content.decode())

    def test_not_the_models_hidden_from_the_index(self):
        # a model whose admin hides it from the index (get_model_perms all
        # False, as Django's index reads it) has no shortcut: its add form is
        # reached from elsewhere, e.g. a popup
        import re
        from unittest.mock import patch

        from django.contrib import admin
        from news.models import Category

        hidden = {"add": False, "change": False, "delete": False, "view": False}
        with patch.object(admin.site.get_model_admin(Category), "get_model_perms", return_value=hidden):
            response = self.client.get("/admin/", follow=True)
        chips = re.findall(r'class="b-chip baton-quick-add" href="([^"]+)"', response.content.decode())
        self.assertEqual(chips, ["/en/admin/auth/group/add/"])

    def test_no_bar_without_additions(self):
        from django.contrib.admin.models import LogEntry

        LogEntry.objects.all().delete()
        response = self.client.get("/admin/", follow=True)
        self.assertNotContains(response, "baton-dashboard-shortcuts")

    def test_not_on_the_index_of_an_app(self):
        response = self.client.get("/admin/news/", follow=True)
        self.assertNotContains(response, "baton-dashboard-shortcuts")


class TestBatonChangeListWithoutChangeList(TestCase):
    """A view of the project can extend admin/change_list.html without a ChangeList,
    as with Django's template: its title then, no crash on the counter."""

    def test_a_page_of_the_project_on_the_change_list_template(self):
        from django.contrib import admin
        from django.template import engines
        from django.template.response import TemplateResponse
        from django.test import RequestFactory

        # as a page of the project does: its breadcrumbs and its content, Django's would fail on them too
        template = engines["django"].from_string(
            '{% extends "admin/change_list.html" %}'
            "{% block breadcrumbs %}{% endblock %}"
            '{% block content %}<p id="contents">The blocks</p>{% endblock %}'
        )
        request = RequestFactory().get("/admin/news/news/contents/")
        request.user = User.objects.create_superuser("super", "super@otto.to.it", "super")
        context = {**admin.site.each_context(request), "title": "Contents of the page"}
        response = TemplateResponse(request, template, context).render()
        self.assertContains(response, "<h1>Contents of the page</h1>", html=True)
        self.assertContains(response, '<p id="contents">The blocks</p>', html=True)
        # the object tools of a list are not there, as in Django's template (they live in its content)
        self.assertNotContains(response, 'class="object-tools"')


class TestBatonFieldsetIncludes(TestCase):
    """baton_fieldset_includes: templates of the project in a fieldset, here a
    tab with no fields of its own (the activity of a user, app/admin.py)."""

    def setUp(self):
        self.admin = User.objects.create_superuser("admin", "admin@otto.to.it", "admin")
        self.client.force_login(self.admin)

    def test_a_tab_made_of_a_template(self):
        from django.contrib.admin.models import ADDITION, LogEntry

        LogEntry.objects.log_actions(
            self.admin.pk, [self.admin], ADDITION, change_message="", single_object=True
        )
        response = self.client.get(f"/admin/app/user/{self.admin.pk}/change/", follow=True)
        self.assertContains(response, 'id="tab-fs-activity"')
        content = response.content.decode()
        start = content.index('class="module aligned b-fieldset tab-fs-activity"')
        fieldset = content[start:content.index("</fieldset>", start)]
        # the template, at the bottom of the fieldset
        self.assertIn('class="baton-fieldset-include baton-fieldset-include-bottom mt-4"', fieldset)
        self.assertIn("baton-user-activity", fieldset)
        self.assertIn("admin", fieldset)
        # no fields: no empty box of fields
        self.assertNotIn("b-fieldset-body", fieldset)

    def test_only_the_fieldsets_with_the_class(self):
        response = self.client.get(f"/admin/app/user/{self.admin.pk}/change/", follow=True)
        self.assertContains(response, "class=\"baton-fieldset-include ", count=1)
