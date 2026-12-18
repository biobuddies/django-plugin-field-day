from typing import Final

from django.db import migrations, models

import django_plugin_field_day


class Migration(migrations.Migration):
    initial = True

    dependencies: Final = []

    operations: Final = [
        migrations.CreateModel(
            name='Service',
            fields=[
                (
                    'id',
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name='ID'
                    ),
                ),
                (
                    'port',
                    django_plugin_field_day.IntegerChoicesField(
                        choices=[
                            (443, 'HTTP over TLS'),
                            (993, 'IMAP over TLS'),
                            (4190, 'ManageSieve with STARTTLS'),
                            (587, 'SMTP message submission with STARTTLS'),
                        ]
                    ),
                ),
            ],
            options={
                'constraints': [
                    models.CheckConstraint(
                        condition=models.Q(('port__in', [443, 993, 4190, 587])),
                        name='tests_service.port in Port',
                    )
                ]
            },
        )
    ]
