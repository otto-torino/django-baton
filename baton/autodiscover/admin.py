from __future__ import annotations

from typing import Any

from django.contrib import admin
from django.http import HttpRequest, HttpResponse
from django.urls import URLPattern, URLResolver, path

from ..config import get_config


class BatonAdminSite(admin.AdminSite):
    site_header = get_config('SITE_HEADER')
    site_title = get_config('SITE_TITLE')
    index_title = get_config('INDEX_TITLE')
    index_template = 'admin/index.html'
    enable_nav_sidebar = False

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """ Registers all apps with BatonAdminSite """
        super(BatonAdminSite, self).__init__(*args, **kwargs)
        # copy registered actions
        self._actions = admin.site._actions
        self._registry.update(admin.site._registry)
        for model in admin.site._registry:
            self.unregister([model])
            self.register([model], type(admin.site._registry[model]))

    def get_urls(self) -> list[URLResolver | URLPattern]:
        # first: the app index of baton (baton/) would take it otherwise
        return [
            path("baton/profile/", self.admin_view(self.profile_view), name="baton_profile"),
            *super().get_urls(),
        ]

    def profile_view(self, request: HttpRequest) -> HttpResponse:
        """The page "My profile" of the member of the staff signed in (baton/profile.py)."""
        from ..profile import profile_view

        return profile_view(request, self.each_context(request))


site = BatonAdminSite()

# override otherwise in admindocs the default admin site is used showing
# the navbar
admin.site = site
