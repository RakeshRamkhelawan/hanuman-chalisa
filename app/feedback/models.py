"""Feedback van een student, bij een vers of algemeen (E7 §5, FR-FBK-01). De leraar verwerkt
die in stap 9 (FR-FBK-02); tot dan leest ze hem in het beheerscherm."""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from inhoud.models import Vers
from kern.models import Tijdstempels

MAX_TEKST = 2000


class Feedback(Tijdstempels):
    class Status(models.TextChoices):
        NIEUW = "nieuw", _("Nieuw")
        VERWERKT = "verwerkt", _("Verwerkt")
        NIET_VERWERKT = "niet_verwerkt", _("Niet verwerkt")

    gebruiker = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="feedback"
    )
    vers = models.ForeignKey(
        Vers, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    tekst = models.CharField(_("feedback"), max_length=MAX_TEKST)
    status = models.CharField(
        _("status"), max_length=13, choices=Status.choices, default=Status.NIEUW
    )
    notitie_leraar = models.CharField(_("notitie van de leraar"), max_length=500, blank=True)

    class Meta:
        verbose_name = _("feedback")
        verbose_name_plural = _("feedback")
        ordering = ["-aangemaakt"]

    def __str__(self) -> str:
        return f"{self.vers or _('Algemeen')} ({self.aangemaakt:%Y-%m-%d})"
