"""Reflecties van een student bij een vers (E7 §5, FR-REF-01/02/05).

Standaard privé. `gedeeld_op` is de eerste keer dat de reflectie gedeeld werd: alleen dan krijgt
de leraar een mail, zodat aan- en uitzetten haar inbox niet volstopt.
"""

import uuid

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from inhoud.models import Vers
from kern.models import Tijdstempels

MAX_TEKST = 5000


class Reflectie(Tijdstempels):
    # E7 §6: in de URL een willekeurig kenmerk, geen oplopend nummer.
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    gebruiker = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reflecties"
    )
    vers = models.ForeignKey(Vers, on_delete=models.CASCADE, related_name="+")
    tekst = models.CharField(_("reflectie"), max_length=MAX_TEKST)
    gedeeld = models.BooleanField(_("gedeeld met de leraar"), default=False)
    gedeeld_op = models.DateTimeField(_("eerst gedeeld op"), null=True, blank=True)

    class Meta:
        verbose_name = _("gedeelde reflectie")
        verbose_name_plural = _("gedeelde reflecties")
        ordering = ["-aangemaakt"]
        indexes = [models.Index(fields=["gebruiker", "vers"])]

    def __str__(self) -> str:
        return f"{self.vers} ({self.aangemaakt:%Y-%m-%d})"
