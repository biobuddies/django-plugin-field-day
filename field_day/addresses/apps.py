"""Country and Region reference tables."""

from django.apps import AppConfig


class AddressesConfig(AppConfig):
    """Prefix the label, so it cannot collide with a project's own addresses app."""

    label = 'field_day_addresses'
    name = 'field_day.addresses'
