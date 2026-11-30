from __future__ import annotations

from typing import Any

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

    # override save, only one theme can be active
    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.active:
            self.__class__.objects.exclude(pk=self.pk).update(active=False)
        super(BatonTheme, self).save(*args, **kwargs)

    class Meta:
        verbose_name = _("admin theme")
        verbose_name_plural = _("admin themes")
