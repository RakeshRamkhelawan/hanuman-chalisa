from django.db import models


class Tijdstempels(models.Model):
    """E7 §5: elke tabel heeft aangemaakt en gewijzigd (UTC)."""

    aangemaakt = models.DateTimeField(auto_now_add=True)
    gewijzigd = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
