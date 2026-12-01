"""The page "My profile" of a member of the staff (BatonAdminSite.profile_view):
their avatar, shown in the header, uploaded, replaced or removed by themselves,
without other permissions. A project with an avatar of its own gives it with
BATON['AVATAR'] instead: a callable (or its dotted path) user -> url or None."""
from __future__ import annotations

from typing import Any, cast

from django import forms
from django.contrib import messages
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.template.response import TemplateResponse
from django.utils.module_loading import import_string
from django.utils.translation import gettext as _

from .config import get_config
from .models import AVATAR_EXTENSIONS, BatonProfile


class BatonProfileForm(forms.ModelForm):
    class Meta:
        model = BatonProfile
        fields = ["avatar"]
        widgets = {
            "avatar": forms.ClearableFileInput(attrs={"accept": ",".join(f".{ext}" for ext in AVATAR_EXTENSIONS)}),
        }


def avatar_url(user: Any) -> str | None:
    """The url of the avatar of a user: BATON['AVATAR'] if set, else the one
    uploaded in Baton, else None (the header shows the initial)."""
    if not getattr(user, "is_authenticated", False):
        return None
    custom = get_config("AVATAR")
    if custom:
        function = import_string(custom) if isinstance(custom, str) else custom
        return function(user) or None
    try:
        profile = user.baton_profile
    except BatonProfile.DoesNotExist:
        return None
    return profile.avatar.url if profile.avatar else None


def profile_view(request: HttpRequest, context: dict[str, Any]) -> HttpResponse:
    # admin_view lets only the staff signed in here
    profile, _created = BatonProfile.objects.get_or_create(user=cast(Any, request.user))
    previous = profile.avatar.name
    form = BatonProfileForm(request.POST or None, request.FILES or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        profile = form.save()
        # the image replaced or removed: its file goes too
        if previous and previous != profile.avatar.name:
            profile.avatar.storage.delete(previous)
        messages.success(request, _("Your profile has been saved."))
        return HttpResponseRedirect(request.path)
    return TemplateResponse(request, "baton/profile.html", {
        **context,
        "title": _("My profile"),
        "form": form,
        "profile": profile,
        "avatar": avatar_url(request.user),
        "custom_avatar": bool(get_config("AVATAR")),
    })
