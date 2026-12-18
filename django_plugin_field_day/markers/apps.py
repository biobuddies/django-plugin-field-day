"""Marker table."""

from django.apps import AppConfig


class MarkersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    label = 'field_day_markers'
    name = 'django_plugin_field_day.markers'
