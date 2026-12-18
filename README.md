# WARNING: Aspirational: Under Construction

# django-plugin-field-day

[![PyPI](https://img.shields.io/pypi/v/django-plugin-field-day.svg)](https://pypi.org/project/django-plugin-field-day/)
[![License](https://img.shields.io/badge/license-BSD%203--Clause-blue.svg)](https://github.com/covingtron/django-plugin-field-day/blob/main/LICENSE)

Additional and improved fields for Django

## Installation

First configure your Django project [to use DJP](https://djp.readthedocs.io/en/latest/installing_plugins.html).

Then install this plugin in the same environment as your Django application.
<!--pytest.mark.skip -->
```bash
uv pip install django-plugin-field-day
```
## Usage

### Negative Left and Right

Negative values passed to `Left` or `Right` measure from the opposite
end. This shines when the head of a string is variable-length but the
tail has a fixed structure. Below, a random dollar-amount prefix
(`$1.00`&nbsp;–&nbsp;`$1000.00`) sits in front of an ISO&nbsp;8601 timestamp so
that no fixed offset can reach the datetime — but the six-character
timezone offset at the right edge is always reachable.

Python — a negative index counts from the right edge regardless of
how long the prefix happens to be:

```python
from datetime import datetime, timezone
from random import randint

iso_8601 = f'${randint(1, 1000)}.{randint(0, 99):02d} {datetime.now(timezone.utc).isoformat()}'
print(iso_8601)

print(
    f'{iso_8601[:-32]}{iso_8601[-32:-22]} {iso_8601[-21:-16]}{iso_8601[-6:]}'.replace(
        '+00:00', ' Z'
    )
)
```

PostgreSQL — `LEFT` and `RIGHT` both accept negative&nbsp;`n`:
`LEFT(s, -6)` returns all but the last six characters and
`RIGHT(s, 6)` returns the last six:

```sql
WITH source (iso_8601) AS (
    SELECT '$' || (random() * 999 + 1)::int::text || '.'
        || lpad((random() * 99)::int::text, 2, '0')
        || ' ' || replace(now()::text, ' ', 'T')
)
SELECT
    iso_8601,
    LEFT(iso_8601, -32)
    || LEFT(RIGHT(iso_8601, 32), 10)
    || ' '
    || LEFT(RIGHT(iso_8601, 21), 5)
    || REPLACE(RIGHT(iso_8601, 6), '+00:00', ' Z') AS rfc_3339
FROM source;
```
```console
iso_8601                                | rfc_3339
----------------------------------------+--------------------------
$720.26 2026-05-14T12:47:32.208036+00:00 | $720.26 2026-05-14 12:47 Z
```

Django ORM — `Left` and `Right` accept the same negative lengths.
The `iso_8601` string is built on the fly with `annotate()`, mirroring
the Python and SQL examples:

```python
from django.contrib.auth.models import User
from django.db.models import CharField, F, IntegerField, Value
from django.db.models.functions import Cast, Concat, Replace
from django.db.models.functions.datetime import Now
from django.db.models.functions.math import Random
from django.db.models.functions.text import LPad
from django_plugin_field_day import Left, Right, StrFTime

qs = User.objects.annotate(
    iso_8601=Concat(
        Value('$'),
        Cast(Cast(Random() * 999 + 1, output_field=IntegerField()), output_field=CharField()),
        Value('.'),
        LPad(
            Cast(Cast(Random() * 99, output_field=IntegerField()), output_field=CharField()),
            2,
            Value('0'),
        ),
        Value(' '),
        StrFTime(Now(), '%Y-%m-%dT%H:%M:%f%z'),
    )
).annotate(
    rfc_3339=Replace(
        Concat(
            Left(F('iso_8601'), -32),
            Left(Right(F('iso_8601'), 32), 10),
            Value(' '),
            Left(Right(F('iso_8601'), 21), 5),
            Right(F('iso_8601'), 6),
        ),
        Value('Z'),
        Value(' Z'),
    )
)
```

Both approaches anchor on the timezone offset (always six characters
wide at the right edge), so the variable-length dollar prefix is
irrelevant — they never need to know where the datetime begins.

That said, negative values aren't strictly required. The same
conversion can be done with `len` / `substring` measured from the left,
though it demands one extra arithmetic step.

Python — `len()` replaces the negative index:

```python
from datetime import datetime, timezone
from random import randint

iso_8601 = f'${randint(1, 1000)}.{randint(0, 99):02d} {datetime.now(timezone.utc).isoformat()}'
print(iso_8601)

end = len(iso_8601)
print(
    (
        f'{iso_8601[: end - 32]}'
        f'{iso_8601[end - 32 : end - 22]} '
        f'{iso_8601[end - 21 : end - 16]}'
        f'{iso_8601[end - 6 :]}'
    ).replace('+00:00', ' Z')
)
```

PostgreSQL — `substring` with `length()` replaces both `LEFT` and
`RIGHT`:

```sql
WITH source (iso_8601) AS (
    SELECT '$' || (random() * 999 + 1)::int::text || '.'
        || lpad((random() * 99)::int::text, 2, '0')
        || ' ' || replace(now()::text, ' ', 'T')
)
SELECT
    substring(iso_8601 FROM 1 FOR end - 32)
    || substring(iso_8601 FROM end - 31 FOR 10)
    || ' '
    || substring(iso_8601 FROM end - 20 FOR 5)
    || replace(substring(iso_8601 FROM end - 5 FOR 6), '+00:00', ' Z')
FROM (
    SELECT *, length(iso_8601) AS end FROM source
) AS variables;
```

Django ORM — `Substr` and `Length` need explicit offsets:

```python
from django.contrib.auth.models import User
from django.db.models import CharField, F, IntegerField, Value
from django.db.models.functions import Cast, Concat, Length, Replace, Substr
from django.db.models.functions.datetime import Now
from django.db.models.functions.math import Random
from django.db.models.functions.text import LPad
from django_plugin_field_day import StrFTime

qs = (
    User.objects
    .annotate(
        iso_8601=Concat(
            Value('$'),
            Cast(Cast(Random() * 999 + 1, output_field=IntegerField()), output_field=CharField()),
            Value('.'),
            LPad(
                Cast(Cast(Random() * 99, output_field=IntegerField()), output_field=CharField()),
                2,
                Value('0'),
            ),
            Value(' '),
            StrFTime(Now(), '%Y-%m-%dT%H:%M:%f%z'),
        )
    )
    .annotate(end=Length(F('iso_8601')))
    .annotate(
        rfc_3339=Replace(
            Concat(
                Substr(F('iso_8601'), 1, F('end') - 32),
                Substr(F('iso_8601'), F('end') - 31, 10),
                Value(' '),
                Substr(F('iso_8601'), F('end') - 20, 5),
                Substr(F('iso_8601'), F('end') - 5, 6),
            ),
            Value('Z'),
            Value(' Z'),
        )
    )
)
```

### Latitude and longitude as integer microdegrees

`MicrodegreeLatitudeField` and `MicrodegreeLongitudeField` read and write float degrees but store
`round(degrees * 1_000_000)` microdegrees in an integer column: 11&nbsp;cm resolution, exact
equality and uniqueness, and 4&nbsp;bytes per coordinate in SQLite instead of an 8-byte double.
Values with at most six decimal places round-trip unchanged, and validators reject latitudes beyond
±90 and longitudes beyond ±180. Existing degrees × 10<sup>6</sup> `IntegerField` columns switch over
with no schema change.

```python
from django.db.models import Model

from django_plugin_field_day.fields import MicrodegreeLatitudeField, MicrodegreeLongitudeField


class Place(Model):
    latitude = MicrodegreeLatitudeField(blank=True, null=True)
    longitude = MicrodegreeLongitudeField(blank=True, null=True)


Place.objects.filter(latitude__range=(35.7, 35.9), longitude__gte=-78.7)
```

Lookups and aggregates such as `Avg` speak degrees. Arithmetic demands an explicit
`output_field` and adds microdegrees, so `F('latitude') + 1` moves 11&nbsp;cm north.

`great_circle_meters` (haversine) and `manhattan_meters` (along a meridian, then the
shorter way along the parallel at the mean latitude) take field names or float degrees and run in
SQL; [tests/test_microdegree_fields.sql](tests/test_microdegree_fields.sql) shows the query.

```python
from django_plugin_field_day.fields import great_circle_meters, manhattan_meters

Place.objects.annotate(
    great_circle_meters=great_circle_meters('latitude', 'longitude', 35.779591, -78.638176),
    manhattan_meters=manhattan_meters('latitude', 'longitude', 35.779591, -78.638176),
).filter(great_circle_meters__lt=5_000).order_by('great_circle_meters')
```

### Marker

`Marker` is a styled map point: microdegree `latitude` and `longitude`, a `name`, lowercase hex
`background_color` and optional `foreground_color`, an `icon` (emoji or a name such as
`maki:cafe`), and `size_pixels` for scaling by spending or any other weight. A blank foreground
picks black or white, whichever contrasts more. Check constraints enforce colors and coordinate
ranges in the database too.

`to_geojson_feature()` emits [simplestyle-spec](https://github.com/mapbox/simplestyle-spec)
properties (`title`, `marker-color`, `marker-symbol`) plus `foreground-color` and `size-pixels`,
ready for Leaflet's `L.geoJSON`.

```python
from django_plugin_field_day.markers.models import Marker

Marker.objects.create(
    background_color='#e69f00', icon='☕', latitude=35.779591, longitude=-78.638176, name='Cafe'
).to_geojson_feature()
```

### Country reference table

The `Country` model is a naturally keyed ISO 3166-1 alpha-2 table: the two-letter `code` is the
primary key, `name` comes straight from Chromium's libaddressinput, and `part_of` links a
dependent territory to its sovereign, so Puerto Rico and the US Virgin Islands resolve to the
US. Room remains for later columns such as a country-level postal-code regex.


```python
from django_plugin_field_day.addresses.models import Country

Country.objects.filter(part_of='US').values_list('code', flat=True)
```

### Choosing models

Functions such as `Left`, `Right`, and `StrFTime` need only an import. `djp.settings(globals())`
installs the apps holding the models a project uses, with no `INSTALLED_APPS` edit. It detects
them by parsing Python files under `BASE_DIR` for imports from this plugin and for strings such
as `'django_plugin_field_day.Country'` in foreign keys and migrations, then writes the result to
`FIELD_DAY_MODELS`; `manage.py diffsettings` shows it. Django installs whole apps, so Country
and Region come together.

Detection misses dynamic references and other installed apps, and tables follow the code. To
pin the choice, set `FIELD_DAY_MODELS` before `djp.settings()`; an empty tuple installs no
tables.

```python
FIELD_DAY_MODELS = ('Country', 'Marker', 'Region')
djp.settings(globals())
```

The addresses app keeps the original `django_plugin_field_day` label, so databases migrated
before the split keep their tables and migration history.

## See Also

* [pycountry](https://github.com/pycountry/pycountry): ISO 3166/4217/15924/639 databases for Python
* [Saleor's address model](https://github.com/saleor/saleor/blob/0a11eb911e006199daa1352ff5b76a07214f43fa/saleor/account/models.py#L63)
* [Odoo's res.partner](https://github.com/odoo/odoo/blob/19.0/odoo/addons/base/models/res_partner.py)
* [OpenStreetMap addr:* keys](https://wiki.openstreetmap.org/wiki/Key:addr:*)
* [vCard ADR field, RFC 6350 §6.3](https://www.rfc-editor.org/info/rfc6350/#section-6.3)
* [Open Location Code (plus codes)](https://github.com/google/open-location-code)
