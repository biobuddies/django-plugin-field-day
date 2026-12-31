"""Model fields."""

from typing import Any

from django import forms
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db.models import Expression, Field, FloatField, Value
from django.db.models.functions import Abs, ASin, Cast, Cos, Least, Pi, Power, Radians, Sin, Sqrt


class MicrodegreeLongitudeField(Field):
    """Degrees east as a float in Python, stored as integer microdegrees in SQL.

    * Resolution is 11 cm
    * Values with up to six decimal places round-trip unchanged
    * Equality and uniqueness are exact
    * SQLite stores at most 4 bytes, instead of an 8-byte double
    * Validators reject longitudes beyond ±180 and latitudes beyond ±90
    * Aggregates such as Avg return degrees, while arithmetic needs an explicit output_field and
      adds microdegrees: F('longitude') + 1 is 11 cm

    Subclass Field, not IntegerField, whose lookups ceil float query values.
    """

    default_validators = [MinValueValidator(-180), MaxValueValidator(180)]  # noqa: RUF012

    def formfield(self, **kwargs: Any) -> Any:  # noqa: D102
        kwargs.setdefault('form_class', forms.FloatField)
        return super().formfield(**kwargs)

    def from_db_value(self, value: int | None, _expression: Any, _connection: Any) -> float | None:  # noqa: D102
        return None if value is None else value / 1_000_000

    def get_internal_type(self) -> str:  # noqa: D102
        return 'IntegerField'

    def get_prep_value(self, value: Any) -> int | None:  # noqa: D102
        return None if value is None else round(float(value) * 1_000_000)

    def to_python(self, value: Any) -> float | None:  # noqa: D102
        return FloatField().to_python(value)


class MicrodegreeLatitudeField(MicrodegreeLongitudeField):
    """Degrees north, from -90 to 90; every valid latitude is also a valid longitude."""

    default_validators = [MinValueValidator(-90), MaxValueValidator(90)]  # noqa: RUF012


EARTH_RADIUS_METERS = 6_371_008.8  # IUGG mean radius


def to_radians(degrees: float | str) -> Radians:
    """Convert float degrees or the name of a microdegree field to a radians expression."""
    return Radians(
        Value(float(degrees))
        if isinstance(degrees, float | int)
        else Cast(degrees, FloatField()) / 1_000_000
    )


def great_circle_meters(
    latitude1: float | str, longitude1: float | str, latitude2: float | str, longitude2: float | str
) -> Expression:
    """Great-circle distance by the haversine formula, given degrees or microdegree field names."""
    latitude1_radians, latitude2_radians = to_radians(latitude1), to_radians(latitude2)
    return (
        2
        * EARTH_RADIUS_METERS
        * ASin(
            Sqrt(
                Power(Sin((latitude2_radians - latitude1_radians) / 2), 2)
                + Cos(latitude1_radians)
                * Cos(latitude2_radians)
                * Power(Sin((to_radians(longitude2) - to_radians(longitude1)) / 2), 2)
            )
        )
    )


def manhattan_meters(
    latitude1: float | str, longitude1: float | str, latitude2: float | str, longitude2: float | str
) -> Expression:
    """Distance along a meridian plus the shorter way along the parallel at the mean latitude."""
    latitude1_radians, latitude2_radians = to_radians(latitude1), to_radians(latitude2)
    longitude_difference_radians = Abs(to_radians(longitude2) - to_radians(longitude1))
    return EARTH_RADIUS_METERS * (
        Abs(latitude2_radians - latitude1_radians)
        + Least(longitude_difference_radians, 2 * Pi() - longitude_difference_radians)
        * Cos((latitude1_radians + latitude2_radians) / 2)
    )
