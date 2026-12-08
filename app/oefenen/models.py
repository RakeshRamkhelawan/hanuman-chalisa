"""Oefenen en leerkaarten (E7 §5, FR-OEF-01 t/m 03, FR-WRD-02).

Een `Poging` is één keer een station doorlopen: zo zijn de beste en de laatste score te tonen
(FR-OEF-03). Een poging is `afgerond` zodra elke vraag van het station een antwoord heeft.
"""

from typing import Any

from django.conf import settings
from django.db import models
from django.db.models import Count, Q
from django.utils.translation import gettext_lazy as _

from inhoud.models import Oefenvraag, Woord
from kern.models import Tijdstempels


class Poging(Tijdstempels):
    gebruiker = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pogingen"
    )
    station = models.PositiveSmallIntegerField(_("station"))
    afgerond = models.BooleanField(_("afgerond"), default=False)

    class Meta:
        verbose_name = _("poging")
        verbose_name_plural = _("pogingen")
        ordering = ["aangemaakt"]

    def __str__(self) -> str:
        return f"{self.station} ({self.aangemaakt:%Y-%m-%d %H:%M})"


class Resultaat(Tijdstempels):
    gebruiker = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="resultaten"
    )
    poging = models.ForeignKey(Poging, on_delete=models.CASCADE, related_name="resultaten")
    oefenvraag = models.ForeignKey(Oefenvraag, on_delete=models.CASCADE, related_name="+")
    gekozen = models.PositiveSmallIntegerField(_("gekozen optie"))
    goed = models.BooleanField(_("goed"))

    class Meta:
        verbose_name = _("resultaat")
        verbose_name_plural = _("resultaten")
        ordering = ["aangemaakt"]
        constraints = [
            models.UniqueConstraint(fields=["poging", "oefenvraag"], name="resultaat_uniek")
        ]

    def __str__(self) -> str:
        return str(self.oefenvraag)


def scores(gebruiker: Any, station: int) -> dict[str, Any] | None:
    """FR-OEF-02/03: de laatste en de beste afgeronde poging, elk met `goed` en `totaal`."""
    return scores_per_station(gebruiker, station=station).get(station)


def scores_per_station(gebruiker: Any, **filter: Any) -> dict[int, dict[str, Any]]:
    """`scores` voor alle stations in één databasevraag (NFR-PRF-06)."""
    per_station: dict[int, list[Any]] = {}
    for poging in gebruiker.pogingen.filter(afgerond=True, **filter).annotate(
        goed=Count("resultaten", filter=Q(resultaten__goed=True)), totaal=Count("resultaten")
    ):
        per_station.setdefault(poging.station, []).append(poging)
    # afgerond: minstens één antwoord, dus totaal > 0
    return {
        station: {"laatste": p[-1], "beste": max(p, key=lambda x: x.goed / x.totaal)}
        for station, p in per_station.items()
    }


class Leerkaart(Tijdstempels):
    class Status(models.TextChoices):
        KEN_IK = "ken_ik", _("Ken ik")
        OEFENEN = "oefenen", _("Nog oefenen")

    gebruiker = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="leerkaarten"
    )
    woord = models.ForeignKey(Woord, on_delete=models.CASCADE, related_name="+")
    status = models.CharField(_("status"), max_length=10, choices=Status.choices)

    class Meta:
        verbose_name = _("leerkaart")
        verbose_name_plural = _("leerkaarten")
        constraints = [
            models.UniqueConstraint(fields=["gebruiker", "woord"], name="leerkaart_uniek")
        ]

    def __str__(self) -> str:
        return f"{self.woord} {self.status}"
