"""Country and Region reference tables."""

from django.apps import AppConfig


class AddressesConfig(AppConfig):
    """Keep the original app label, so existing tables and migration history carry over."""

    label = 'django_plugin_field_day'
    name = 'django_plugin_field_day.addresses'
