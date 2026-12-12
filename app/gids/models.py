"""Gesprekken met de gids en de tellers voor de limieten (E7 §5, FR-GDS-04/06/13/15).

Een gesprek hoort bij één student en één vers, en is alleen voor die student zichtbaar. Een
Dagteller zonder gebruiker is het totaal van alle studenten samen; een Dagteller zonder vers telt
voor alle verzen van die gebruiker samen (FR-GDS-04/13). Met een vers erbij (FR-GDS-15) telt hij
hoeveel vragen die gebruiker die dag over dát vers heeft gesteld.
"""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from inhoud.models import Vers
from kern.models import Tijdstempels

# De vaste weigertekst. Het model antwoordt WEIGEREN (opdracht.md) en de app zet deze tekst
# ervoor in de plaats: zo staat hij er altijd foutloos. Onder een weigering hoort geen bronregel.
WEIGERTEKST = (
    "Ik help je graag, maar alleen met de Hanuman Chalisa: de verzen, hun betekenis, "
    "uitspraak en achtergrond. Heb je daar een vraag over?"
)


class Gesprek(Tijdstempels):
    gebruiker = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="gids_gesprekken"
    )
    vers = models.ForeignKey(Vers, on_delete=models.CASCADE, related_name="+")

    class Meta:
        verbose_name = _("gesprek met de gids")
        verbose_name_plural = _("gesprekken met de gids")
        constraints = [
            models.UniqueConstraint(fields=["gebruiker", "vers"], name="gesprek_uniek"),
        ]

    def __str__(self) -> str:
        return f"{self.vers} ({self.aangemaakt:%Y-%m-%d})"


class Bericht(Tijdstempels):
    class Rol(models.TextChoices):
        STUDENT = "student", _("student")
        GIDS = "gids", _("gids")

    gesprek = models.ForeignKey(Gesprek, on_delete=models.CASCADE, related_name="berichten")
    rol = models.CharField(_("rol"), max_length=10, choices=Rol.choices)
    tekst = models.TextField(_("tekst"))
    tokens_in = models.PositiveIntegerField(default=0)
    tokens_uit = models.PositiveIntegerField(default=0)
    model = models.CharField(max_length=60, blank=True)
    # Leeg, of de soort uit de moderatie (FR-GDS-12); op de vraag en op de weigering erna.
    geweigerd = models.CharField(max_length=40, blank=True)
    # FR-KEN-05: [titel, auteur of traditie] van de meegestuurde kennisblokken, voor de bronregel.
    bronnen = models.JSONField(default=list, blank=True)

    class Meta:
        verbose_name = _("bericht")
        verbose_name_plural = _("berichten")
        ordering = ["aangemaakt", "pk"]

    def __str__(self) -> str:
        return f"{self.get_rol_display()} ({self.aangemaakt:%Y-%m-%d %H:%M})"

    @property
    def bronregel(self) -> str:
        # pylint: disable-next=not-an-iterable
        return "; ".join(f"{titel} ({auteur})" for titel, auteur in self.bronnen)

    @property
    def is_weigering(self) -> bool:
        return bool(self.geweigerd) or self.tekst.strip().strip('"') == WEIGERTEKST


class Dagteller(Tijdstempels):
    gebruiker = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="+",
    )
    vers = models.ForeignKey(
        Vers,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="+",
    )
    datum = models.DateField(_("datum"))
    aantal = models.PositiveIntegerField(_("aantal"), default=0)

    class Meta:
        verbose_name = _("dagteller")
        verbose_name_plural = _("dagtellers")
        constraints = [
            # Ook maar één regel per (gebruiker, datum, vers)-combinatie, inclusief de lege
            # waarden: de totaalregel (gebruiker leeg) en de per-student-regel (vers leeg).
            models.UniqueConstraint(
                fields=["gebruiker", "datum", "vers"],
                name="dagteller_uniek",
                nulls_distinct=False,
            ),
        ]

    def __str__(self) -> str:
        return f"{self.datum}: {self.aantal}"
