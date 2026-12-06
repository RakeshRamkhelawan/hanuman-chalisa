"""Kennisbank voor de gids (E7 §5, ADR 0027, P18): documenten uit `kennis/`, geknipt in blokken
met een vector van Mistral Embed, en gekoppeld aan verzen, personen, episodes en thema's."""

from django.db import models
from django.utils.translation import gettext_lazy as _
from pgvector.django import HnswIndex, VectorField

from kern.models import Tijdstempels

AFMETING = 1024  # Mistral Embed


class Document(Tijdstempels):
    class Licentie(models.TextChoices):  # FR-KEN-08
        EIGEN_TEKST = "eigen-tekst", _("eigen tekst")
        SAMENVATTING = "samenvatting", _("samenvatting in eigen woorden, met bron")
        PUBLIEK_DOMEIN = "publiek-domein", _("publiek domein (vóór 1929)")
        TOESTEMMING = "toestemming", _("met schriftelijke toestemming")

    class Status(models.TextChoices):  # FR-KEN-02
        CONCEPT = "concept", _("concept")
        GOEDGEKEURD = "goedgekeurd", _("goedgekeurd")
        INGETROKKEN = "ingetrokken", _("ingetrokken")

    pad = models.CharField(_("pad"), max_length=255, unique=True)  # relatief aan kennis/
    titel = models.CharField(_("titel"), max_length=200)
    bron = models.TextField(_("bron"))
    auteur_traditie = models.CharField(_("auteur of traditie"), max_length=200)
    soort = models.CharField(_("soort"), max_length=40)
    licentie = models.CharField(_("licentie"), max_length=20, choices=Licentie.choices)
    status = models.CharField(_("status"), max_length=20, choices=Status.choices)
    goedgekeurd_door = models.CharField(_("goedgekeurd door"), max_length=100, blank=True)
    goedgekeurd_op = models.DateField(_("goedgekeurd op"), null=True, blank=True)
    inhoud_hash = models.CharField(max_length=64, editable=False)
    geimporteerd_op = models.DateTimeField(_("geïmporteerd op"))

    class Meta:
        verbose_name = _("kennisdocument")
        verbose_name_plural = _("kennisdocumenten")
        ordering = ["pad"]

    def __str__(self) -> str:
        return self.pad


class Blok(Tijdstempels):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="blokken")
    volgnummer = models.PositiveIntegerField(_("volgnummer"))
    tekst = models.TextField(_("tekst"))
    tokens = models.PositiveIntegerField(_("tokens"))  # geschat, zie kennis.documenten
    embedding = VectorField(dimensions=AFMETING)

    class Meta:
        verbose_name = _("kennisblok")
        verbose_name_plural = _("kennisblokken")
        ordering = ["document", "volgnummer"]
        constraints = [
            models.UniqueConstraint(fields=["document", "volgnummer"], name="blok_uniek"),
        ]
        indexes = [
            HnswIndex(
                name="blok_embedding",
                fields=["embedding"],
                m=16,
                ef_construction=64,
                opclasses=["vector_cosine_ops"],
            ),
        ]

    def __str__(self) -> str:
        return f"{self.document} #{self.volgnummer}"


class Koppeling(models.Model):
    """FR-KEN-06: een blok hoort bij een vers, persoon, episode of thema uit de kop."""

    class Soort(models.TextChoices):
        VERS = "vers", _("vers")
        PERSOON = "persoon", _("persoon")
        EPISODE = "episode", _("episode")
        THEMA = "thema", _("thema")

    blok = models.ForeignKey(Blok, on_delete=models.CASCADE, related_name="koppelingen")
    soort = models.CharField(_("soort"), max_length=10, choices=Soort.choices)
    waarde = models.CharField(_("waarde"), max_length=100)

    class Meta:
        verbose_name = _("koppeling")
        verbose_name_plural = _("koppelingen")
        indexes = [models.Index(fields=["soort", "waarde"], name="koppeling_soort_waarde")]

    def __str__(self) -> str:
        return f"{self.soort}: {self.waarde}"
