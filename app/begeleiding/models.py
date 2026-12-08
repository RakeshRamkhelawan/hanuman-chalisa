"""Begeleiding door de leraar (E7 §5): notities, opdrachten en reacties."""

import uuid
from typing import Any

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from inhoud.models import Vers
from kern.models import Tijdstempels
from reflecties.models import Reflectie

MAX_NOTITIE = 2000
MAX_TOELICHTING = 1000
MAX_REACTIE = 2000


class Notitie(Tijdstempels):
    """FR-LER-03: hoort bij de student, niet bij de leraar; een volgende leraar ziet hem ook.
    De student ziet hem nooit."""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notities"
    )
    schrijver = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    tekst = models.CharField(_("notitie"), max_length=MAX_NOTITIE)

    class Meta:
        verbose_name = _("notitie")
        verbose_name_plural = _("notities")
        ordering = ["-aangemaakt"]

    def __str__(self) -> str:
        return f"{self.aangemaakt:%Y-%m-%d}"


class Opdracht(Tijdstempels):
    """FR-OPD-01/02: hoort bij de student, zoals een notitie; een volgende leraar ziet hem ook."""

    # E7 §6: in de URL een willekeurig kenmerk, geen oplopend nummer.
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="opdrachten"
    )
    schrijver = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    vers = models.ForeignKey(
        Vers, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    station = models.PositiveSmallIntegerField(
        _("station"), null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(6)]
    )
    toelichting = models.CharField(_("toelichting"), max_length=MAX_TOELICHTING)
    streefdatum = models.DateField(_("streefdatum"), null=True, blank=True)
    afgerond_op = models.DateTimeField(_("afgerond op"), null=True, blank=True)
    gelezen_op = models.DateTimeField(_("gelezen op"), null=True, blank=True)

    class Meta:
        verbose_name = _("opdracht")
        verbose_name_plural = _("opdrachten")
        ordering = ["-aangemaakt"]

    def __str__(self) -> str:
        return f"{self.aangemaakt:%Y-%m-%d}"


class Reactie(Tijdstempels):
    """FR-OPD-03: de reactie van een leraar op een gedeelde reflectie."""

    reflectie = models.ForeignKey(Reflectie, on_delete=models.CASCADE, related_name="reacties")
    schrijver = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    tekst = models.CharField(_("reactie"), max_length=MAX_REACTIE)
    gelezen_op = models.DateTimeField(_("gelezen op"), null=True, blank=True)

    class Meta:
        verbose_name = _("reactie")
        verbose_name_plural = _("reacties")
        ordering = ["aangemaakt"]

    def __str__(self) -> str:
        return f"{self.aangemaakt:%Y-%m-%d}"


def ongelezen(student: Any) -> int:
    """FR-OPD-04: opdrachten en reacties die de student nog niet op Berichten zag."""
    return (
        Opdracht.objects.filter(student=student, gelezen_op=None).count()
        + Reactie.objects.filter(reflectie__gebruiker=student, gelezen_op=None).count()
    )
