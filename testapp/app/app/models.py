from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    """The user of the testapp (AUTH_USER_MODEL): Django's, with an avatar,
    shown by Baton in the header (BATON['AVATAR'] = "app.models.avatar_url")."""

    avatar = models.ImageField(_("avatar"), upload_to="avatars/", blank=True)

    class Meta(AbstractUser.Meta):
        swappable = "AUTH_USER_MODEL"
        verbose_name = _("user")
        verbose_name_plural = _("users")


def avatar_url(user):
    """For BATON['AVATAR']: the url of the avatar of a user, or None."""
    return user.avatar.url if getattr(user, "avatar", None) else None
