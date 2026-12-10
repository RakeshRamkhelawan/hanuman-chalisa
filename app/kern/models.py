from django.db import models
from django.utils.translation import gettext_lazy as _


class Tijdstempels(models.Model):
    """E7 §5: elke tabel heeft aangemaakt en gewijzigd (UTC)."""

    aangemaakt = models.DateTimeField(auto_now_add=True)
    gewijzigd = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Beveiligingslog(Tijdstempels):
    """SEC-LOG-01/02 (E7 §5): wie, wat en vanaf welk netwerk; `aangemaakt` is de tijd. Nooit een
    wachtwoord, link, sleutel, e-mailadres of inhoud. Na 90 dagen weg (`ruim_tokens_op`,
    SEC-LOG-03)."""

    class Soort(models.TextChoices):
        INLOGGEN_GELUKT = "inloggen_gelukt", _("Inloggen gelukt")
        INLOGGEN_MISLUKT = "inloggen_mislukt", _("Inloggen mislukt")
        GEBLOKKEERD = "geblokkeerd", _("Geblokkeerd na te veel pogingen")
        WACHTWOORD_GEWIJZIGD = "wachtwoord_gewijzigd", _("Wachtwoord gewijzigd")
        EMAIL_GEWIJZIGD = "email_gewijzigd", _("E-mailadres gewijzigd")
        TWEESTAP_AAN = "tweestap_aan", _("Tweestapsverificatie aangezet")
        TWEESTAP_UIT = "tweestap_uit", _("Tweestapsverificatie uitgezet")
        CODE_FOUT = "code_fout", _("Foute code bij inloggen")
        TOEGANG_GEWEIGERD = "toegang_geweigerd", _("Toegang geweigerd")
        GEGEVENS_GEDOWNLOAD = "gegevens_gedownload", _("Gegevens gedownload")
        ACCOUNT_VERWIJDERD = "account_verwijderd", _("Account verwijderd")
        ROL_GEWIJZIGD = "rol_gewijzigd", _("Rol gewijzigd")
        GIDS_GESCHORST = "gids_geschorst", _("Gids tijdelijk uitgeschakeld")
        BEGELEIDER_GEWIJZIGD = "begeleider_gewijzigd", _("Begeleider gewijzigd")
        STUDENT_GEBLOKKEERD = "student_geblokkeerd", _("Student geblokkeerd door de leraar")
        STUDENT_GEDEBLOKKEERD = "student_gedeblokkeerd", _("Student gedeblokkeerd door de leraar")
        SESSIES_BEEINDIGD = "sessies_beeindigd", _("Sessies beëindigd")  # #155
        # ADR 0041 (#166): de beheerder geeft accounts via een uitnodiging.
        UITNODIGING_VERSTUURD = "uitnodiging_verstuurd", _("Uitnodiging verstuurd")
        UITNODIGING_INGETROKKEN = "uitnodiging_ingetrokken", _("Uitnodiging ingetrokken")
        UITNODIGING_AANVAARD = "uitnodiging_aanvaard", _("Account gemaakt via uitnodiging")
        # ASVS V16.3.3 (#152): een bot of een overbelasting, niet een account.
        LOKVELD = "lokveld", _("Lokveld ingevuld bij aanmelden")
        AANMELDLIMIET = "aanmeldlimiet", _("Aanmeldlimiet bereikt")
        SNELHEIDSLIMIET = "snelheidslimiet", _("Snelheidslimiet bereikt")

    gebeurtenis = models.CharField(_("gebeurtenis"), max_length=30, choices=Soort.choices)
    # Een getal, geen verwijzing: de regel blijft staan als het account verdwijnt (stap 10).
    gebruiker_id = models.PositiveBigIntegerField(_("gebruiker-ID"), null=True, blank=True)
    ip = models.CharField(_("IP-adres (ingekort)"), max_length=43, blank=True)
    extra = models.JSONField(_("extra"), default=dict, blank=True)

    class Meta:
        verbose_name = _("beveiligingsgebeurtenis")
        verbose_name_plural = _("beveiligingslog")
        ordering = ["-aangemaakt"]
        indexes = [models.Index(fields=["aangemaakt"])]

    def __str__(self) -> str:
        return f"{self.get_gebeurtenis_display()} ({self.aangemaakt:%Y-%m-%d %H:%M})"


class Snelheidsteller(Tijdstempels):
    """Verzoeken per IP-adres (of IPv6-blok) in de lopende minuut (SEC-SRV-02, ADR 0037).
    Een regel van een eerdere minuut gaat meteen weg; het adres blijft hier niet staan."""

    sleutel = models.CharField(_("IP-adres of blok"), max_length=43, primary_key=True)
    minuut = models.PositiveBigIntegerField(_("minuut sinds 1970"))
    aantal = models.PositiveIntegerField(_("aantal"))

    class Meta:
        verbose_name = _("snelheidsteller")
        verbose_name_plural = _("snelheidstellers")
        indexes = [models.Index(fields=["minuut"])]

    def __str__(self) -> str:
        return f"{self.sleutel}: {self.aantal}"


class Backupronde(Tijdstempels):
    """Uitkomst van elke back-up (#171), geschreven door `backup.py` met psql; het dashboard
    toont de laatste. Geen persoonsgegevens."""

    gelukt = models.BooleanField(_("gelukt"))
    grootte = models.PositiveBigIntegerField(_("grootte in bytes"), default=0)

    class Meta:
        verbose_name = _("back-upronde")
        verbose_name_plural = _("back-uprondes")
        ordering = ["-aangemaakt"]

    def __str__(self) -> str:
        return f"{'gelukt' if self.gelukt else 'mislukt'} ({self.aangemaakt:%Y-%m-%d %H:%M})"
