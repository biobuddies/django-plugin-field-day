"""Tests for IntegerChoicesField: a bad port must fail at whichever level it enters."""

from collections.abc import Callable
from json import dumps
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, connection
from django.forms import modelform_factory
from pytest import mark, raises

from tests.models import Port, Service


@mark.django_db
def test_valid_ports_pass_every_level():
    service = Service(port=Port.IMAPS)
    service.full_clean()
    service.save()
    Service.objects.update(port=Port.SUBMISSION)
    assert Service.objects.get().port == 587


@mark.django_db
def test_full_clean_rejects_bad_port():
    with raises(ValidationError) as error:
        Service(port=80).full_clean()
    assert error.value.message_dict == {'port': ['Value 80 is not a valid choice.']}


def test_form_selects_and_rejects_bad_port():
    form = modelform_factory(Service, fields=['port'])({'port': '80'})
    assert '<select name="port"' in str(form['port'])
    assert form.errors == {
        'port': ['Select a valid choice. 80 is not one of the available choices.']
    }


def load_fixture(tmp_path: Path) -> None:
    fixture = tmp_path / 'service.json'
    fixture.write_text(dumps([{'model': 'tests.service', 'pk': 1, 'fields': {'port': 80}}]))
    call_command('loaddata', fixture, verbosity=0)


@mark.django_db
@mark.parametrize(
    'bypass',
    (
        lambda _tmp_path: Service(port=80).save(),
        lambda _tmp_path: Service.objects.bulk_create([Service(port=80)]),
        lambda _tmp_path: (
            Service.objects.create(port=Port.HTTPS) and Service.objects.update(port=80)
        ),
        lambda _tmp_path: connection.cursor().execute(
            'INSERT INTO tests_service (port) VALUES (80)'
        ),
        lambda _tmp_path: call_command(
            'shell_plus', command='Service.objects.create(port=80)', quiet_load=True
        ),
        load_fixture,
    ),
    ids=('save', 'bulk_create', 'update', 'sql', 'shell_plus', 'loaddata'),
)
def test_database_rejects_bad_port(bypass: Callable[[Path], object], tmp_path: Path):
    with raises(IntegrityError, match=r'tests_service\.port in Port'):
        bypass(tmp_path)
