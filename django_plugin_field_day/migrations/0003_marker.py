from typing import Final

import django.core.validators
from django.db import migrations, models

import django_plugin_field_day.fields


class Migration(migrations.Migration):
    dependencies: Final = [('django_plugin_field_day', '0002_region')]

    operations: Final = [
        migrations.CreateModel(
            name='Marker',
            fields=[
                (
                    'id',
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name='ID'
                    ),
                ),
                (
                    'background_color',
                    models.CharField(
                        max_length=7,
                        validators=[django.core.validators.RegexValidator('^#[0-9a-f]{6}$')],
                    ),
                ),
                (
                    'foreground_color',
                    models.CharField(
                        blank=True,
                        max_length=7,
                        validators=[django.core.validators.RegexValidator('^#[0-9a-f]{6}$')],
                    ),
                ),
                ('icon', models.TextField(blank=True)),
                ('latitude', django_plugin_field_day.fields.MicrodegreeLatitudeField()),
                ('longitude', django_plugin_field_day.fields.MicrodegreeLongitudeField()),
                ('name', models.TextField()),
                ('size_pixels', models.PositiveSmallIntegerField(default=24)),
            ],
            options={
                'constraints': [
                    models.CheckConstraint(
                        condition=models.Q(
                            ('background_color__regex', '^#[0-9a-f]{6}$'),
                            models.Q(
                                ('foreground_color', ''),
                                ('foreground_color__regex', '^#[0-9a-f]{6}$'),
                                _connector='OR',
                            ),
                        ),
                        name='marker_colors_are_lowercase_hex',
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            ('latitude__range', (-90, 90)), ('longitude__range', (-180, 180))
                        ),
                        name='marker_coordinates_in_range',
                    ),
                ]
            },
        )
    ]
