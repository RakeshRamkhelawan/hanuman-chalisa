"""ADR 0035: de rol beheerder, de begeleider van een student en een kenmerk voor de URL.

Het kenmerk in drie stappen: een unieke standaardwaarde geeft bij toevoegen aan elke bestaande rij
dezelfde UUID, dus eerst leeg toevoegen, dan per rij vullen, dan pas uniek maken.
"""

import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def vul_kenmerk(apps, schema_editor):
    Gebruiker = apps.get_model("accounts", "Gebruiker")
    for pk in Gebruiker.objects.values_list("pk", flat=True):
        Gebruiker.objects.filter(pk=pk).update(kenmerk=uuid.uuid4())


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0004_token_nieuw_email"),
    ]

    operations = [
        migrations.AlterField(
            model_name="gebruiker",
            name="rol",
            field=models.CharField(
                choices=[("student", "Student"), ("leraar", "Leraar"), ("beheerder", "Beheerder")],
                default="student",
                editable=False,
                max_length=10,
            ),
        ),
        migrations.RemoveConstraint(model_name="gebruiker", name="geldige_rol"),
        migrations.AddConstraint(
            model_name="gebruiker",
            constraint=models.CheckConstraint(
                condition=models.Q(rol__in=["student", "leraar", "beheerder"]), name="geldige_rol"
            ),
        ),
        migrations.AddField(
            model_name="gebruiker",
            name="begeleider",
            field=models.ForeignKey(
                blank=True,
                editable=False,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="studenten",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="gebruiker",
            name="kenmerk",
            field=models.UUIDField(editable=False, null=True),
        ),
        migrations.RunPython(vul_kenmerk, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="gebruiker",
            name="kenmerk",
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
        ),
    ]
