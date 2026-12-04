from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.utils.translation import gettext_lazy as _

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    # the fieldsets of Django's admin of the users, each in a tab of Baton
    fieldsets = (
        (
            _("Account"),
            {
                "fields": ("username", "password"),
                "classes": (
                    "baton-tabs-init",
                    "baton-tab-fs-personal",
                    "baton-tab-fs-permissions",
                    "baton-tab-fs-dates",
                    "baton-tab-fs-activity",
                ),
            },
        ),
        (_("Personal info"), {"fields": ("first_name", "last_name", "email"), "classes": ("tab-fs-personal",)}),
        (
            _("Permissions"),
            {
                "fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions"),
                "classes": ("tab-fs-permissions",),
            },
        ),
        (_("Important dates"), {"fields": ("last_login", "date_joined"), "classes": ("tab-fs-dates",)}),
        # no fields: a tab made of a template (baton_fieldset_includes)
        (_("Activity"), {"fields": (), "classes": ("tab-fs-activity",)}),
    )
    baton_fieldset_includes = [
        ("admin/app/user/activity.html", "tab-fs-activity", "bottom"),
    ]
    list_display = ("username", "email", "first_name", "last_name", "is_staff", "is_superuser")
    baton_tab_icons = {
        "main-tab": "key-round",
        "fs-personal": "user",
        "fs-permissions": "shield-check",
        "fs-dates": "calendar",
        "fs-activity": "history",
    }
