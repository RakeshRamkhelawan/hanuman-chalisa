"""Leerinhoud (E7 §5, ADR 0009): los van wat studenten doen, ingelezen uit `skill/`."""

import unicodedata
from typing import Any

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q, QuerySet
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _

from kern.models import Tijdstempels

SOORTEN = [
    "klank",
    "woord",
    "verhaal",
    "stemmen",
    "binnenkant",
    "stilte",
]  # ADR 0034, in deze volgorde


class UitDeSkill(Tijdstempels):
    """`bron_hash` is de inhoud zoals de laatste import hem schreef; wijkt de database
    daarvan af, dan heeft Loes de tekst aangepast en overschrijft de import hem niet (FR-INH-01)."""

    bron_hash = models.CharField(max_length=64, blank=True, editable=False)
    taal = models.CharField(max_length=5, default="nl", editable=False)  # ADR 0021

    class Meta:
        abstract = True

    def save(self, *args: Any, **kwargs: Any) -> None:
        # Een browser stuurt tekstvakken met \r\n; de skill en de import kennen alleen \n.
        for veld in self._meta.concrete_fields:
            if isinstance(waarde := getattr(self, veld.attname), str):
                setattr(self, veld.attname, waarde.replace("\r\n", "\n"))
        super().save(*args, **kwargs)


class Vers(UitDeSkill):
    code = models.CharField(_("code"), max_length=3, unique=True)
    volgorde = models.PositiveSmallIntegerField(_("volgorde"), unique=True)
    station = models.PositiveSmallIntegerField(_("station"))
    devanagari = models.TextField(_("Devanagari"))
    transliteratie = models.TextField(_("transliteratie"))
    vertaling = models.TextField(_("vertaling"))
    titel = models.CharField(_("titel"), max_length=120, blank=True)

    class Meta:
        verbose_name = _("vers")
        verbose_name_plural = _("verzen")
        ordering = ["volgorde"]
        constraints = [
            models.CheckConstraint(condition=Q(volgorde__range=(1, 43)), name="vers_volgorde"),
            models.CheckConstraint(condition=Q(station__range=(1, 6)), name="vers_station"),
        ]

    def __str__(self) -> str:
        return self.code

    @property
    def naam(self) -> str:
        """Zoals een student het vers noemt: Doha 1, Vers 18, Slotdoha."""
        if self.code == "SD":
            return gettext("Slotdoha")
        if self.code.startswith("D"):
            # pylint: disable-next=unsubscriptable-object  # een CharField is tekst
            return gettext("Doha %(n)s") % {"n": self.code[1:]}
        return gettext("Vers %(n)s") % {"n": self.code}


class Laag(UitDeSkill):
    class Soort(models.TextChoices):
        KLANK = "klank", _("Klank")
        WOORD = "woord", _("Woord")
        VERHAAL = "verhaal", _("Verhaal")
        STEMMEN = "stemmen", _("Stemmen")
        BINNENKANT = "binnenkant", _("Binnenkant")
        STILTE = "stilte", _("Stilte")

    vers = models.ForeignKey(Vers, on_delete=models.CASCADE, related_name="lagen")
    soort = models.CharField(_("soort"), max_length=10, choices=Soort.choices)
    tekst = models.TextField(_("tekst"))
    bronnen = models.TextField(_("bronnen"), blank=True)

    class Meta:
        verbose_name = _("laag")
        verbose_name_plural = _("lagen")
        constraints = [
            models.UniqueConstraint(fields=["vers", "soort", "taal"], name="laag_uniek"),
            models.CheckConstraint(condition=Q(soort__in=SOORTEN), name="laag_soort"),
        ]

    def __str__(self) -> str:
        return f"{self.vers} {self.soort}"


class WoordQuerySet(QuerySet["Woord"]):
    def zoek(self, term: str) -> "WoordQuerySet":
        """FR-WRD-01: zoeken in het woord en in de betekenis, zonder op accenten en hoofdletters
        te letten: "sri" vindt "śrī"."""
        term = _plat(term)
        # shortcut: filtert in Python; prima voor de ~50 woorden uit de skill. Bij duizenden
        # woorden naar `unaccent` in PostgreSQL.
        return self.filter(
            pk__in=[w.pk for w in self if term in _plat(w.woord) or term in _plat(w.betekenis)]
        )


def _plat(tekst: str) -> str:
    """Kleine letters zonder accenten: "Śrī" wordt "sri"."""
    ontleed = unicodedata.normalize("NFKD", tekst.casefold())
    return "".join(teken for teken in ontleed if not unicodedata.combining(teken))


class Woord(UitDeSkill):
    woord = models.CharField(_("woord"), max_length=120, unique=True)
    devanagari = models.CharField(_("Devanagari"), max_length=120, blank=True)
    betekenis = models.TextField(_("betekenis"))
    verzen = models.JSONField(_("verzen"), default=list, blank=True)

    objects = WoordQuerySet.as_manager()

    class Meta:
        verbose_name = _("woord")
        verbose_name_plural = _("woorden")
        ordering = ["woord"]

    def __str__(self) -> str:
        return self.woord


class Oefenvraag(UitDeSkill):
    """FR-OEF-01: meerkeuzevragen per station, uit `skill/oefenvragen/station-<n>.md`."""

    station = models.PositiveSmallIntegerField(_("station"))
    nummer = models.PositiveSmallIntegerField(_("nummer"))
    vraag = models.TextField(_("vraag"))
    opties = models.JSONField(_("opties"), default=list)
    juist = models.PositiveSmallIntegerField(_("juiste optie"))
    uitleg = models.TextField(_("uitleg"), blank=True)

    class Meta:
        verbose_name = _("oefenvraag")
        verbose_name_plural = _("oefenvragen")
        ordering = ["station", "nummer"]
        constraints = [
            models.CheckConstraint(condition=Q(station__range=(1, 6)), name="oefenvraag_station"),
            models.UniqueConstraint(fields=["station", "nummer", "taal"], name="oefenvraag_uniek"),
        ]

    def __str__(self) -> str:
        return f"{self.station}.{self.nummer}"

    def clean(self) -> None:
        if not 3 <= len(self.opties) <= 5:
            raise ValidationError({"opties": _("Geef 3 tot 5 opties.")})
        if self.juist >= len(self.opties):
            raise ValidationError({"juist": _("Kies een van de opties als juiste antwoord.")})
