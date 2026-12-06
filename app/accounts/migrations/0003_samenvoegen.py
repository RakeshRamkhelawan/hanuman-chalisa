# Voegt de migraties van #26 (herstelcodes) en #27 (bekende apparaten) samen.

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_bekendapparaat"),
        ("accounts", "0002_herstelcode"),
    ]

    operations = []
