"""Tests for microdegree latitude and longitude fields and distances."""

from pathlib import Path

from django.core.exceptions import FieldError, ValidationError
from django.db import connection
from django.db.models import Avg, ExpressionWrapper, F, Model
from pytest import approx, fixture, mark, raises
from sqlfluff import fix

from django_plugin_field_day.fields import (
    MicrodegreeLatitudeField,
    MicrodegreeLongitudeField,
    great_circle_meters,
    manhattan_meters,
)


class Place(Model):  # noqa: DJ008
    latitude = MicrodegreeLatitudeField(blank=True, null=True)
    longitude = MicrodegreeLongitudeField(blank=True, null=True)

    class Meta:  # noqa: D106
        app_label = 'django_plugin_field_day'


@fixture(scope='session')
def django_db_setup(django_db_setup, django_db_blocker):  # noqa: ANN001, ARG001 extend
    with django_db_blocker.unblock(), connection.schema_editor() as editor:
        editor.create_model(Place)


@mark.django_db
def test_degrees_round_trip_through_integer_microdegrees():
    Place.objects.create(latitude=35.779591, longitude=-78.638176)

    with connection.cursor() as cursor:
        cursor.execute('SELECT latitude, longitude FROM django_plugin_field_day_place')
        assert cursor.fetchall() == [(35_779_591, -78_638_176)]
    assert Place.objects.values_list('latitude', 'longitude').get() == (35.779591, -78.638176)


@mark.django_db
def test_float_lookups_compare_degrees():
    Place.objects.create(latitude=35.5, longitude=-78.0)

    assert Place.objects.filter(latitude__gte=35.5).exists()
    assert not Place.objects.filter(latitude__gt=35.4999995).exclude(latitude__gte=35.5).exists()
    assert Place.objects.filter(latitude__range=(35.499999, 35.500001)).exists()


@mark.django_db
def test_aggregates_convert_but_arithmetic_sees_microdegrees():
    Place.objects.bulk_create([
        Place(latitude=1.0, longitude=2.0),
        Place(latitude=2.0, longitude=2.0),
    ])

    assert Place.objects.aggregate(average=Avg('latitude')) == {'average': 1.5}
    with raises(FieldError, match='Cannot infer type'):
        Place.objects.annotate(nudged=F('latitude') + 1).first()
    assert (
        Place.objects
        .annotate(
            nudged=ExpressionWrapper(F('latitude') + 1, output_field=MicrodegreeLatitudeField())
        )
        .values_list('nudged', flat=True)
        .first()
        == 1.000001
    )


@mark.parametrize(
    ('latitude', 'longitude'), ((-90.000001, 0), (90.000001, 0), (0, -180.000001), (0, 180.000001))
)
def test_validators_reject_out_of_range(latitude: float, longitude: float):
    with raises(ValidationError):
        Place(latitude=latitude, longitude=longitude).full_clean()


@mark.django_db
def test_manhattan_crosses_antimeridian():
    Place.objects.create(latitude=0.0, longitude=-179.0)

    assert Place.objects.values_list(
        manhattan_meters(0.0, 179.0, 'latitude', 'longitude'), flat=True
    ).get() == approx(222_390.16)


@mark.django_db
def test_null_passes_through():
    Place.objects.create()

    assert Place.objects.values_list('latitude', 'longitude').get() == (None, None)


@mark.django_db
@mark.parametrize(
    ('latitude', 'longitude', 'great_circle', 'manhattan'),
    (
        (0.0, 1.0, 111_195.08, 111_195.08),
        (90.0, 0.0, 10_007_557.22, 10_007_557.22),
        (1.0, 1.0, 157_249.60, 222_385.93),
    ),
)
def test_distances_from_origin(
    great_circle: float, latitude: float, longitude: float, manhattan: float
):
    Place.objects.create(latitude=latitude, longitude=longitude)

    assert Place.objects.values_list(
        great_circle_meters(0.0, 0.0, 'latitude', 'longitude'),
        manhattan_meters(0.0, 0.0, 'latitude', 'longitude'),
    ).get() == (approx(great_circle), approx(manhattan))


@mark.skipif(connection.vendor != 'sqlite', reason='checked-in SQL is SQLite dialect')
def test_distance_sql_matches_checked_in_sqlfluff_output():
    """Rewrite the .sql file when the generated query changes, then fail to surface the diff."""
    raleigh = (35.779591, -78.638176)
    path = Path(__file__).with_suffix('.sql')
    formatted = fix(
        str(
            Place.objects
            .annotate(
                great_circle_meters=great_circle_meters('latitude', 'longitude', *raleigh),
                manhattan_meters=manhattan_meters('latitude', 'longitude', *raleigh),
            )
            .order_by('great_circle_meters')
            .query
        )
        + '\n',
        config_path=str(Path(__file__).parent.parent / 'pyproject.toml'),
    )
    if not path.exists() or path.read_text() != formatted:
        path.write_text(formatted)
        raise AssertionError(f'Rewrote {path}; review and commit it')
