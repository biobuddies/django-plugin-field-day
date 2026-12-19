"""Every plugin model at one import path, loaded from its app on first use.

Importing a model whose app is not installed raises Django's usual RuntimeError.
"""

from importlib import import_module
from typing import TYPE_CHECKING

from field_day import APPS_BY_MODEL

if TYPE_CHECKING:
    from field_day.addresses.models import Country, Region
    from field_day.markers.models import Marker

__all__ = ('Country', 'Marker', 'Region')


def __getattr__(name: str) -> type:
    if name not in APPS_BY_MODEL:
        raise AttributeError(f'module {__name__!r} has no attribute {name!r}')
    return getattr(import_module(f'{__package__}.{APPS_BY_MODEL[name]}.models'), name)
