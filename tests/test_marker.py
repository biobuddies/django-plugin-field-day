"""Tests for the Marker model."""

from django.core.exceptions import ValidationError
from django.db import IntegrityError
from pytest import mark, raises

from django_plugin_field_day.markers.models import Marker


@mark.django_db
@mark.parametrize(
    ('background_color', 'foreground_color'),
    (
        ('#000000', '#ffffff'),
        ('#0072b2', '#ffffff'),
        ('#e69f00', '#000000'),
        ('#ffffff', '#000000'),
    ),
)
def test_blank_foreground_contrasts_with_background(background_color: str, foreground_color: str):
    marker = Marker.objects.create(background_color=background_color, latitude=0, longitude=0)

    assert Marker.objects.get(pk=marker.pk).choose_foreground_color() == foreground_color


def test_explicit_foreground_wins():
    assert (
        Marker(background_color='#ffffff', foreground_color='#ffff00').choose_foreground_color()
        == '#ffff00'
    )


@mark.django_db
def test_geojson_feature_puts_longitude_first():
    Marker.objects.create(
        background_color='#e69f00',
        icon='\N{HOT BEVERAGE}',
        latitude=35.779591,
        longitude=-78.638176,
        name='Cafe',
        size_pixels=40,
    )

    assert Marker.objects.get().to_geojson_feature() == {
        'geometry': {'coordinates': [-78.638176, 35.779591], 'type': 'Point'},
        'properties': {
            'foreground-color': '#000000',
            'marker-color': '#e69f00',
            'marker-symbol': '\N{HOT BEVERAGE}',
            'size-pixels': 40,
            'title': 'Cafe',
        },
        'type': 'Feature',
    }


@mark.django_db
@mark.parametrize(
    'fields',
    (
        {'background_color': '#E69F00'},
        {'background_color': 'orange'},
        {'foreground_color': '#fff'},
        {'latitude': 90.000001},
        {'longitude': -180.000001},
    ),
)
def test_database_rejects_bad_colors_and_coordinates(fields: dict):
    valid = {'background_color': '#e69f00', 'latitude': 0, 'longitude': 0, 'name': 'Cafe'}
    Marker(**valid).full_clean()
    marker = Marker(**{**valid, **fields})

    with raises(ValidationError):
        marker.full_clean()
    with raises(IntegrityError):
        marker.save()
