"""Het reciteerlogboek (E7 §5, FR-REC-02): op welke dag een student hoe vaak gereciteerd heeft."""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from kern.models import Tijdstempels

MAX_AANTAL = 1008


class Logregel(Tijdstempels):
    gebruiker = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="logregels"
    )
    datum = models.DateField(_("datum"))
    aantal = models.PositiveSmallIntegerField(
        _("aantal keer gereciteerd"),
        validators=[MinValueValidator(1), MaxValueValidator(MAX_AANTAL)],
    )
    notitie = models.CharField(_("notitie"), max_length=500, blank=True)

    class Meta:
        verbose_name = _("logregel")
        verbose_name_plural = _("logregels")
        ordering = ["-datum", "-aangemaakt"]
        constraints = [
            models.CheckConstraint(
                condition=Q(aantal__range=(1, MAX_AANTAL)), name="logregel_aantal"
            )
        ]

    def __str__(self) -> str:
        return f"{self.datum} {self.aantal}×"
