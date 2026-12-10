"""Gebruikers en links (E7 §5). Beheerder wordt iemand alleen met `manage.py zet_rol`; leraar ook
via de beheerpagina (FR-ACC-10, ADR 0041)."""

import hashlib
import secrets
import uuid
from datetime import timedelta
from typing import Any

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.utils.translation import gettext_lazy as _

from kern.models import Tijdstempels


class GebruikerManager(BaseUserManager["Gebruiker"]):
    def create_user(self, email: str, wachtwoord: str | None = None, **velden: Any) -> "Gebruiker":
        gebruiker = self.model(email=email, **velden)
        gebruiker.set_password(wachtwoord)
        gebruiker.save(using=self._db)
        return gebruiker

    def get_by_natural_key(self, username: str | None) -> "Gebruiker":
        return self.get(email=(username or "").lower())


class Gebruiker(Tijdstempels, AbstractBaseUser):
    class Rol(models.TextChoices):
        STUDENT = "student", _("Student")
        LERAAR = "leraar", _("Leraar")
        BEHEERDER = "beheerder", _("Beheerder")

    class Herkomst(models.TextChoices):
        SOCIALE_MEDIA = "sociale_media", _("Sociale media")
        TEMPEL = "tempel", _("Tempel of satsang")
        BEKENDE = "bekende", _("Via een bekende")
        ZOEKMACHINE = "zoekmachine", _("Zoekmachine")
        ANDERS = "anders", _("Anders")

    email = models.EmailField(_("e-mailadres"), max_length=254, unique=True)
    naam = models.CharField(_("naam"), max_length=80)
    # Niet bewerkbaar: geen enkel formulier kan dit veld tonen of opslaan (FR-ACC-10).
    rol = models.CharField(max_length=10, choices=Rol.choices, default=Rol.STUDENT, editable=False)
    email_bevestigd = models.DateTimeField(null=True, blank=True)
    herkomst = models.CharField(_("hoe ken je ons"), max_length=20, choices=Herkomst.choices)
    leeftijd_bevestigd = models.BooleanField(_("16 jaar of ouder"))
    toestemming_op = models.DateTimeField()
    toestemming_versie = models.CharField(max_length=20)
    gids_toestemming_op = models.DateTimeField(null=True, blank=True)
    laatst_actief = models.DateTimeField(default=timezone.now)
    inactief_gewaarschuwd_op = models.DateTimeField(null=True, blank=True)
    geblokkeerd = models.BooleanField(default=False)
    # E7 §6: in de URL van het studentdetail een willekeurig kenmerk, geen oplopend nummer.
    kenmerk = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    # FR-LER-07, ADR 0035: leeg = de beheerder. Alleen de beheerder wijzigt het, in de app.
    begeleider = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name="studenten",
    )

    objects = GebruikerManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["naam"]

    class Meta:
        verbose_name = _("gebruiker")
        verbose_name_plural = _("gebruikers")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(leeftijd_bevestigd=True), name="leeftijd_bevestigd"
            ),
            models.CheckConstraint(
                condition=models.Q(rol__in=["student", "leraar", "beheerder"]), name="geldige_rol"
            ),
        ]

    @property
    def is_active(self) -> bool:  # type: ignore[override]
        """Een geblokkeerd account kan niet inloggen (FR-LER-04)."""
        return not self.geblokkeerd

    @property
    def is_leraar(self) -> bool:
        """Leraar of beheerder: begeleidt studenten en heeft de strengere inlogregels (ADR 0035)."""
        return self.rol in (self.Rol.LERAAR, self.Rol.BEHEERDER)

    @property
    def is_beheerder(self) -> bool:
        return self.rol == self.Rol.BEHEERDER

    # Voor het beheerscherm (kern.beheer, SEC-TOE-04): alleen de beheerder, en dan alles.
    @property
    def is_staff(self) -> bool:
        return self.is_active and self.is_beheerder

    def has_perm(self, perm: str, obj: object = None) -> bool:
        return self.is_staff

    def has_module_perms(self, app_label: str) -> bool:
        return self.is_staff

    def get_session_auth_hash(self) -> str:
        """Elke sessie vervalt bij een ander wachtwoord of een andere rol (SEC-SES-02/05)."""
        sleutel = "accounts.Gebruiker.get_session_auth_hash"
        return salted_hmac(sleutel, f"{self.password}:{self.rol}", algorithm="sha256").hexdigest()

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.email = self.email.lower()
        super().save(*args, **kwargs)


def _hash(ruw: str) -> str:
    return hashlib.sha256(ruw.encode()).hexdigest()


class BekendApparaat(Tijdstempels):
    """Een browser waarmee de leraar eerder inlogde (FR-ACC-11). Alleen de hash van het kenmerk
    uit de cookie; het kenmerk zelf staat alleen in die browser."""

    gebruiker = models.ForeignKey(Gebruiker, on_delete=models.CASCADE, related_name="apparaten")
    kenmerk_hash = models.CharField(max_length=64)
    eerst_gezien = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["gebruiker", "kenmerk_hash"], name="apparaat_uniek")
        ]

    @classmethod
    def nieuw(cls, gebruiker: Gebruiker, kenmerk: str) -> bool:
        """Legt het apparaat vast; True als het nog niet bekend was."""
        _, gemaakt = cls.objects.get_or_create(gebruiker=gebruiker, kenmerk_hash=_hash(kenmerk))
        return gemaakt

    @classmethod
    def bekend(cls, email: str, kenmerk: str | None) -> bool:
        """Logde de gebruiker met dit adres eerder in vanuit deze browser?"""
        return (
            bool(kenmerk)
            and cls.objects.filter(
                gebruiker__email=email, kenmerk_hash=_hash(kenmerk or "")
            ).exists()
        )


class Token(Tijdstempels):
    """Link voor bevestigen, herstellen of e-mail wijzigen; alleen de hash (SEC-AUT-06)."""

    class Soort(models.TextChoices):
        BEVESTIGEN = "bevestigen", _("E-mail bevestigen")
        HERSTELLEN = "herstellen", _("Wachtwoord herstellen")
        EMAIL_WIJZIGEN = "email_wijzigen", _("E-mail wijzigen")

    gebruiker = models.ForeignKey(Gebruiker, on_delete=models.CASCADE, related_name="tokens")
    soort = models.CharField(max_length=20, choices=Soort.choices)
    token_hash = models.CharField(max_length=64, unique=True)
    verloopt_op = models.DateTimeField()
    gebruikt_op = models.DateTimeField(null=True, blank=True)
    # Alleen bij e-mail wijzigen: het adres dat pas na klikken op de link het inlogadres wordt.
    nieuw_email = models.EmailField(max_length=254, blank=True)

    @classmethod
    def maak(
        cls, gebruiker: Gebruiker, soort: str, geldig: timedelta, nieuw_email: str = ""
    ) -> str:
        """Geeft het token voor in de link; dat wordt nergens bewaard."""
        ruw = secrets.token_urlsafe(32)
        cls.objects.create(
            gebruiker=gebruiker,
            soort=soort,
            token_hash=_hash(ruw),
            verloopt_op=timezone.now() + geldig,
            nieuw_email=nieuw_email,
        )
        return ruw

    @classmethod
    def geldig(cls, ruw: str, soort: str) -> "Token | None":
        """Niet gebruikt en niet verlopen; gebruik_op zetten doet de aanroeper bij gebruik."""
        return cls.objects.filter(
            token_hash=_hash(ruw),
            soort=soort,
            gebruikt_op__isnull=True,
            verloopt_op__gt=timezone.now(),
        ).first()


class Uitnodiging(Tijdstempels):
    """Een account dat de beheerder klaarzet (FR-LER-09, ADR 0041). Het account zelf ontstaat pas
    als de uitgenodigde de link opent en zelf wachtwoord, 16+ en toestemming geeft; zo heeft elk
    account die toestemming. Van de link staat alleen de hash hier (SEC-AUT-06)."""

    GELDIG = timedelta(days=7)

    class Rol(models.TextChoices):  # nooit beheerder: die rol blijft op de server (FR-ACC-10)
        STUDENT = "student", _("Student")
        LERAAR = "leraar", _("Leraar")

    naam = models.CharField(_("naam"), max_length=80)
    email = models.EmailField(_("e-mailadres"), max_length=254, unique=True)
    rol = models.CharField(_("rol"), max_length=10, choices=Rol.choices)
    begeleider = models.ForeignKey(
        Gebruiker, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    door = models.ForeignKey(
        Gebruiker, on_delete=models.SET_NULL, null=True, related_name="uitnodigingen"
    )
    token_hash = models.CharField(max_length=64, unique=True)
    verloopt_op = models.DateTimeField()

    def __str__(self) -> str:
        return f"Uitnodiging {self.pk}"

    def nieuwe_link(self) -> str:
        """Een nieuwe link van 7 dagen; de vorige werkt dan niet meer. Geeft het token."""
        ruw = secrets.token_urlsafe(32)
        self.token_hash, self.verloopt_op = _hash(ruw), timezone.now() + self.GELDIG
        self.email = self.email.lower()
        self.save()
        return ruw

    @classmethod
    def geldig(cls, ruw: str) -> "Uitnodiging | None":
        return cls.objects.filter(token_hash=_hash(ruw), verloopt_op__gt=timezone.now()).first()


class Herstelcode(Tijdstempels):
    """Eenmalige code voor als de authenticator-app er niet is; alleen de hash (SEC-AUT-04).
    Niet django-otp's otp_static: dat bewaart de codes leesbaar."""

    AANTAL = 10

    gebruiker = models.ForeignKey(Gebruiker, on_delete=models.CASCADE, related_name="herstelcodes")
    code_hash = models.CharField(max_length=64)
    gebruikt_op = models.DateTimeField(null=True, blank=True)

    @staticmethod
    def _schoon(code: str) -> str:
        return code.replace("-", "").replace(" ", "").lower()

    @classmethod
    def maak(cls, gebruiker: Gebruiker) -> list[str]:
        """Vervangt alle codes van de gebruiker; geeft de nieuwe, die nergens bewaard worden."""
        cls.objects.filter(gebruiker=gebruiker).delete()
        # 112 bits per code: dan mag de hash zonder salt (ASVS V6.5.2, #152); uit de hash in een
        # back-up valt de code niet terug te rekenen.
        codes = [secrets.token_hex(14) for _ in range(cls.AANTAL)]
        Herstelcode.objects.bulk_create(
            [Herstelcode(gebruiker=gebruiker, code_hash=_hash(c)) for c in codes]
        )
        return ["-".join(c[i : i + 4] for i in range(0, len(c), 4)) for c in codes]

    @classmethod
    def gebruik(cls, gebruiker: Gebruiker, code: str) -> bool:
        """True als de code klopt en nog niet gebruikt was; daarna werkt hij niet meer."""
        nu = timezone.now()
        return (
            cls.objects.filter(
                gebruiker=gebruiker, code_hash=_hash(cls._schoon(code)), gebruikt_op__isnull=True
            ).update(gebruikt_op=nu, gewijzigd=nu)
            == 1
        )
