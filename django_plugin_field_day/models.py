"""Reference tables for well-validated address fields."""

from django.core.validators import RegexValidator
from django.db.models import (
    PROTECT,
    CharField,
    CheckConstraint,
    ForeignKey,
    Model,
    PositiveSmallIntegerField,
    Q,
    TextField,
)

from django_plugin_field_day.fields import MicrodegreeLatitudeField, MicrodegreeLongitudeField


class Country(Model):
    """ISO 3166-1 alpha-2 country, naturally keyed by its two-letter code.

    part_of links a dependent territory to its sovereign, so US-associated codes like PR and
    VI resolve to US; postal-code regexes and similar fields may join it later.
    """

    code = CharField(max_length=2, primary_key=True)
    name = CharField(max_length=50)
    part_of = ForeignKey('self', PROTECT, blank=True, null=True, related_name='parts')

    def __str__(self) -> str:  # noqa: D105
        return f'{self.code} {self.name}'


class Region(Model):
    """ISO 3166-2 subdivision, naturally keyed by the qualified code ('US-CA').

    The country is LEFT(code, 2); a ForeignKey to Country is left off for now. A directly
    administered place needs no special casing: Singapore simply has no Region, while Shanghai
    can take a synthetic eponymous row (code 'CN-SH', name 'Shanghai') should an address there
    want a non-null region.
    """

    code = CharField(primary_key=True, max_length=6)
    name = CharField(max_length=50)

    def __str__(self) -> str:  # noqa: D105
        return f'{self.code} {self.name}'


HEX_COLOR_PATTERN = '^#[0-9a-f]{6}$'


class Marker(Model):
    """Styled map point; a blank foreground_color means black or white, whichever contrasts more.

    icon holds an emoji or an icon name such as 'maki:cafe' or 'fa-mug-hot', never a font code
    point, which shifts between font versions. size_pixels lets spending or another weight scale
    the marker.
    """

    background_color = CharField(max_length=7, validators=[RegexValidator(HEX_COLOR_PATTERN)])
    foreground_color = CharField(
        blank=True, max_length=7, validators=[RegexValidator(HEX_COLOR_PATTERN)]
    )
    icon = TextField(blank=True)
    latitude = MicrodegreeLatitudeField()
    longitude = MicrodegreeLongitudeField()
    name = TextField()
    size_pixels = PositiveSmallIntegerField(default=24)

    class Meta:  # noqa: D106
        constraints = (
            CheckConstraint(
                condition=Q(background_color__regex=HEX_COLOR_PATTERN)
                & (Q(foreground_color='') | Q(foreground_color__regex=HEX_COLOR_PATTERN)),
                name='marker_colors_are_lowercase_hex',
            ),
            CheckConstraint(
                condition=Q(latitude__range=(-90, 90), longitude__range=(-180, 180)),
                name='marker_coordinates_in_range',
            ),
        )

    def __str__(self) -> str:  # noqa: D105
        return f'{self.icon} {self.name}'.strip()

    def choose_foreground_color(self) -> str:
        """Return foreground_color, else black or white by WCAG 2 relative luminance."""
        if self.foreground_color:
            return self.foreground_color
        red, green, blue = (
            channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
            for channel in (
                int(self.background_color[index : index + 2], 16) / 255 for index in (1, 3, 5)
            )
        )
        # Contrast ratios with black and white tie at luminance sqrt(1.05 * 0.05) - 0.05
        return '#000000' if 0.2126 * red + 0.7152 * green + 0.0722 * blue > 0.1791 else '#ffffff'

    def to_geojson_feature(self) -> dict:
        """GeoJSON Feature with simplestyle-spec properties, foreground-color, and size-pixels."""
        return {
            'geometry': {'coordinates': [self.longitude, self.latitude], 'type': 'Point'},
            'properties': {
                'foreground-color': self.choose_foreground_color(),
                'marker-color': self.background_color,
                'marker-symbol': self.icon,
                'size-pixels': self.size_pixels,
                'title': self.name,
            },
            'type': 'Feature',
        }
