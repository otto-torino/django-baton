"""Baton 6: a theme is a few values (colors, radius, density, font) plus extra
CSS. The CSS of the themes of Baton 5 moves to the extra CSS; the themes
written for Baton 5 (on its --bs-baton-* variables, gone) are deactivated, as
they also redefine variables of Django that break the dark theme."""

from typing import Any

from django.db import migrations, models

import baton.theme


def deactivate_baton5_themes(apps: Any, schema_editor: Any) -> None:
    BatonTheme = apps.get_model("baton", "BatonTheme")
    BatonTheme.objects.filter(active=True, css__contains="--bs-baton").update(active=False)


class Migration(migrations.Migration):

    dependencies = [
        ("baton", "0002_alter_batontheme_options_alter_batontheme_active_and_more"),
    ]

    operations = [
        migrations.RenameField(model_name="batontheme", old_name="theme", new_name="css"),
        migrations.AlterField(
            model_name="batontheme",
            name="css",
            field=models.TextField(
                blank=True,
                help_text="Added after the values above, for the rest: other --baton-* variables, also only in the dark theme (:root[data-theme='dark']).",
                verbose_name="extra CSS",
            ),
        ),
        migrations.AddField(
            model_name="batontheme",
            name="primary",
            field=models.CharField(
                blank=True,
                help_text="The main buttons (Save, Add). A CSS color, e.g. #1f883d.",
                max_length=64,
                validators=[baton.theme.validate_color],
                verbose_name="primary color",
            ),
        ),
        migrations.AddField(
            model_name="batontheme",
            name="accent",
            field=models.CharField(
                blank=True,
                help_text="Links, focus and selection. A CSS color, e.g. #0969da.",
                max_length=64,
                validators=[baton.theme.validate_color],
                verbose_name="accent color",
            ),
        ),
        migrations.AddField(
            model_name="batontheme",
            name="radius",
            field=models.CharField(
                blank=True,
                choices=[("none", "none"), ("small", "small"), ("medium", "medium"), ("large", "large")],
                help_text="Of buttons, fields and cards; empty for the default (medium).",
                max_length=16,
                verbose_name="corner radius",
            ),
        ),
        migrations.AddField(
            model_name="batontheme",
            name="density",
            field=models.CharField(
                blank=True,
                choices=[("comfortable", "comfortable"), ("compact", "compact")],
                help_text="Compact lowers the fields, the buttons and the rows of the lists.",
                max_length=16,
                verbose_name="density",
            ),
        ),
        migrations.AddField(
            model_name="batontheme",
            name="font",
            field=models.CharField(
                blank=True,
                help_text="A list of font families, e.g. Inter, sans-serif; the project loads the font.",
                max_length=255,
                validators=[baton.theme.validate_font],
                verbose_name="font",
            ),
        ),
        migrations.RunPython(deactivate_baton5_themes, migrations.RunPython.noop),
    ]
