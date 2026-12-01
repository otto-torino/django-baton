from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class AppConfig(AppConfig):
    name = "app"
    # the users of the testapp (app.models.User)
    verbose_name = _("Accounts")
