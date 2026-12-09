"""Wachtwoordregels (SEC-AUT-01, SEC-AUT-09)."""

from typing import Any

from django.contrib.auth.password_validation import MinimumLengthValidator
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _


class MinimaleLengte(MinimumLengthValidator):
    """Django 5.2 heeft geen Nederlandse tekst voor deze melding; anders zag de student Engels."""

    def get_error_message(self) -> str:
        return _("Dit wachtwoord is te kort: gebruik minstens %(n)d tekens.") % {
            "n": self.min_length
        }

    def get_help_text(self) -> str:
        return _("Gebruik minstens %(n)d tekens.") % {"n": self.min_length}


class Contextwoorden:
    """ASVS V6.1.2/V6.2.11 (#152): geen woorden van deze site in een wachtwoord; die probeert een
    aanvaller als eerste. Dezelfde lijst staat in E4 bij SEC-AUT-01."""

    WOORDEN = ("hanuman", "chalisa", "sanskritisetu")

    def validate(self, password: str, user: Any = None) -> None:
        if any(woord in password.lower() for woord in self.WOORDEN):
            raise ValidationError(self.get_help_text(), code="contextwoord")

    def get_help_text(self) -> str:
        return _("Gebruik geen woorden van deze site, zoals “hanuman” of “chalisa”.")


class LeraarMinimaleLengte(MinimaleLengte):
    """SEC-AUT-09: de leraar minstens 16 tekens. Alleen te toetsen als de gebruiker bekend is:
    bij aanmelden is iedereen student, bij een nieuw wachtwoord geeft het formulier hem mee."""

    def __init__(self, min_length: int = 16) -> None:
        super().__init__(min_length)

    def validate(self, password: str, user: Any = None) -> None:
        if getattr(user, "is_leraar", False):
            super().validate(password, user)

    def get_error_message(self) -> str:
        tekst = _(
            "Voor het leraarsaccount is dit wachtwoord te kort: gebruik minstens %(n)d tekens."
        )
        return tekst % {"n": self.min_length}

    def get_help_text(self) -> str:
        return _("Voor het leraarsaccount minstens %(n)d tekens.") % {"n": self.min_length}
