"""Models exercising django_plugin_field_day fields in tests only."""

from django.db.models import IntegerChoices, Model

from django_plugin_field_day import IntegerChoicesField


class Port(IntegerChoices):
    HTTPS = 443, 'HTTP over TLS'
    IMAPS = 993, 'IMAP over TLS'
    MANAGESIEVE = 4190, 'ManageSieve with STARTTLS'
    SUBMISSION = 587, 'SMTP message submission with STARTTLS'


class Service(Model):  # noqa: DJ008 test-only
    port = IntegerChoicesField(choices=Port)
