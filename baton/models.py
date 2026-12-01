from __future__ import annotations

from typing import Any

import os
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from .theme import validate_color, validate_font


class BatonTheme(models.Model):
    """A theme of the admin, applied when active (only one is). Its values
    replace the ones of BATON['THEME']; the empty ones keep them."""

    RADIUS_CHOICES = [
        ("none", _("none")),
        ("small", _("small")),
        ("medium", _("medium")),
        ("large", _("large")),
    ]
    DENSITY_CHOICES = [
        ("comfortable", _("comfortable")),
        ("compact", _("compact")),
    ]

    id = models.AutoField(primary_key=True, verbose_name=_("id"))
    name = models.CharField(_("name"), max_length=255)
    primary = models.CharField(
        _("primary color"), max_length=64, blank=True, validators=[validate_color],
        help_text=_("The main buttons (Save, Add). A CSS color, e.g. #1f883d."),
    )
    accent = models.CharField(
        _("accent color"), max_length=64, blank=True, validators=[validate_color],
        help_text=_("Links, focus and selection. A CSS color, e.g. #0969da."),
    )
    primary_dark = models.CharField(
        _("primary color (dark)"), max_length=64, blank=True, validators=[validate_color],
        help_text=_("The primary color in the dark theme; empty for the one above."),
    )
    accent_dark = models.CharField(
        _("accent color (dark)"), max_length=64, blank=True, validators=[validate_color],
        help_text=_("The accent color in the dark theme; empty for the one above."),
    )
    radius = models.CharField(
        _("corner radius"), max_length=16, blank=True, choices=RADIUS_CHOICES,
        help_text=_("Of buttons, fields and cards; empty for the default (medium)."),
    )
    density = models.CharField(
        _("density"), max_length=16, blank=True, choices=DENSITY_CHOICES,
        help_text=_("Compact lowers the fields, the buttons and the rows of the lists."),
    )
    font = models.CharField(
        _("font"), max_length=255, blank=True, validators=[validate_font],
        help_text=_("A list of font families, e.g. Inter, sans-serif; the project loads the font."),
    )
    css = models.TextField(
        _("extra CSS"), blank=True,
        help_text=_(
            "Added after the values above, for the rest: other --baton-* variables, "
            "also only in the dark theme (:root[data-theme='dark'])."
        ),
    )
    active = models.BooleanField(_("active"), default=False)

    def __str__(self) -> str:
        return self.name

    def clean(self) -> None:
        # a color of the dark theme needs its light one: the light theme would have none
        errors = {
            f"{color}_dark": _("Give the color of the light theme too.")
            for color in ("primary", "accent")
            if getattr(self, f"{color}_dark") and not getattr(self, color)
        }
        if errors:
            raise ValidationError(errors)

    # override save, only one theme can be active
    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.active:
            self.__class__.objects.exclude(pk=self.pk).update(active=False)
        super(BatonTheme, self).save(*args, **kwargs)

    class Meta:
        verbose_name = _("admin theme")
        verbose_name_plural = _("admin themes")


# the avatar of a member of the staff: an image, not too large (a FileField, not
# an ImageField, which would need Pillow in every project); no SVG, which can
# carry scripts
AVATAR_EXTENSIONS = ["jpg", "jpeg", "png", "webp", "gif"]
AVATAR_MAX_SIZE = 2 * 1024 * 1024


def validate_avatar_size(file: Any) -> None:
    if file.size > AVATAR_MAX_SIZE:
        raise ValidationError(_("The image must be smaller than 2 MB."))


def avatar_path(instance: BatonProfile, filename: str) -> str:
    # a new name at each upload: the browsers do not show the old one from their cache
    extension = os.path.splitext(filename)[1].lower()
    return f"baton/avatars/{instance.user_id}-{uuid4().hex[:10]}{extension}"


class BatonProfile(models.Model):
    """What a member of the staff sets about themselves in Baton: their avatar,
    shown in the header (see the page "My profile", baton/profile.html)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="baton_profile", verbose_name=_("user"),
    )
    avatar = models.FileField(
        _("avatar"), upload_to=avatar_path, blank=True,
        validators=[FileExtensionValidator(AVATAR_EXTENSIONS), validate_avatar_size],
        help_text=_("A JPEG, PNG, WebP or GIF image, up to 2 MB; square images look best."),
    )

    def __str__(self) -> str:
        return str(self.user)

    class Meta:
        verbose_name = _("profile")
        verbose_name_plural = _("profiles")
