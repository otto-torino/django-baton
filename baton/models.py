from __future__ import annotations

from typing import Any

from django.contrib.admin.models import LogEntry
from django.core.exceptions import ValidationError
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
    FONT_SIZE_CHOICES = [
        ("small", _("small")),
        ("medium", _("medium")),
        ("large", _("large")),
        ("x-large", _("extra large")),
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
    sidebar = models.CharField(
        _("sidebar color"), max_length=64, blank=True, validators=[validate_color],
        help_text=_("The background of the sidebar; its text, borders and hover follow. A CSS color, e.g. #0b3a46."),
    )
    sidebar_dark = models.CharField(
        _("sidebar color (dark)"), max_length=64, blank=True, validators=[validate_color],
        help_text=_("The sidebar in the dark theme; empty for the one above, darkened."),
    )
    surface = models.CharField(
        _("surface color"), max_length=64, blank=True, validators=[validate_color],
        help_text=_("The background of the boxes (fieldsets, lists, cards); their headers follow. A light CSS color, e.g. #fbf8f1."),
    )
    surface_dark = models.CharField(
        _("surface color (dark)"), max_length=64, blank=True, validators=[validate_color],
        help_text=_("The boxes in the dark theme; empty for the one above, darkened."),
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
    font_size = models.CharField(
        _("text size"), max_length=16, blank=True, choices=FONT_SIZE_CHOICES,
        help_text=_("Of the whole admin, which grows or shrinks with it; empty for the default (medium)."),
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
            for color in ("primary", "accent", "sidebar", "surface")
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


class History(LogEntry):
    """Django's log of the admin under a name of Baton's, for its page of the
    history of every action (BatonLogEntryAdmin, BATON['HISTORY'])."""

    class Meta:
        proxy = True
        verbose_name = _("action")
        verbose_name_plural = _("history")

    def __str__(self) -> str:
        # LogEntry's ("Changed “x” — y.") makes a long title, repeating the details
        return f"{self.get_action_flag_display()}: {self.object_repr}"
