"""Begeleiding door de leraar (E7 §5). Opdrachten en reacties volgen in #49."""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from kern.models import Tijdstempels

MAX_NOTITIE = 2000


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
