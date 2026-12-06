from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("inhoud", "0001_initial"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="oefenvraag",
            options={
                "ordering": ["station", "nummer"],
                "verbose_name": "oefenvraag",
                "verbose_name_plural": "oefenvragen",
            },
        ),
        migrations.AddField(
            model_name="oefenvraag",
            name="nummer",
            # De tabel is nog leeg (#32 schreef geen vragen); 1 vult alleen de definitie.
            field=models.PositiveSmallIntegerField(default=1, verbose_name="nummer"),
            preserve_default=False,
        ),
        migrations.AddConstraint(
            model_name="oefenvraag",
            constraint=models.UniqueConstraint(
                fields=("station", "nummer", "taal"), name="oefenvraag_uniek"
            ),
        ),
    ]
