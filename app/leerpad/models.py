"""Voortgang van een student (E7 §5, FR-VRS-03): welke lagen gelezen zijn en welke verzen afgerond.

Het laatst geopende vers (FR-PAD-05) is het vers van de `Voortgang` met de jongste `gewijzigd`:
elke keer dat een laag opent, wordt die regel opnieuw opgeslagen.
"""

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from inhoud.models import Laag, Vers
from kern.models import Tijdstempels


class Voortgang(Tijdstempels):
    gebruiker = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="voortgang"
    )
    vers = models.ForeignKey(Vers, on_delete=models.CASCADE, related_name="+")
    soort = models.CharField(_("laag"), max_length=10, choices=Laag.Soort.choices)
    gelezen_op = models.DateTimeField(_("gelezen op"), default=timezone.now)

    class Meta:
        verbose_name = _("gelezen laag")
        verbose_name_plural = _("gelezen lagen")
        constraints = [
            models.UniqueConstraint(fields=["gebruiker", "vers", "soort"], name="voortgang_uniek")
        ]

    def __str__(self) -> str:
        return f"{self.vers} {self.soort}"


class VersAfgerond(Tijdstempels):
    gebruiker = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="afgerond"
    )
    vers = models.ForeignKey(Vers, on_delete=models.CASCADE, related_name="+")
    afgerond_op = models.DateTimeField(_("afgerond op"), default=timezone.now)

    class Meta:
        verbose_name = _("afgerond vers")
        verbose_name_plural = _("afgeronde verzen")
        constraints = [
            models.UniqueConstraint(fields=["gebruiker", "vers"], name="vers_afgerond_uniek")
        ]

    def __str__(self) -> str:
        return str(self.vers)
