"""Wachtwoordregels (SEC-AUT-01, SEC-AUT-09)."""

from typing import Any

from django.contrib.auth.password_validation import MinimumLengthValidator
from django.utils.translation import gettext as _

from accounts.models import Gebruiker


class MinimaleLengte(MinimumLengthValidator):
    """Django 5.2 heeft geen Nederlandse tekst voor deze melding; anders zag de student Engels."""

    def get_error_message(self) -> str:
        return _("Dit wachtwoord is te kort: gebruik minstens %(n)d tekens.") % {
            "n": self.min_length
        }

    def get_help_text(self) -> str:
        return _("Gebruik minstens %(n)d tekens.") % {"n": self.min_length}


class LeraarMinimaleLengte(MinimaleLengte):
    """SEC-AUT-09: de leraar minstens 16 tekens. Alleen te toetsen als de gebruiker bekend is:
    bij aanmelden is iedereen student, bij een nieuw wachtwoord geeft het formulier hem mee."""

    def __init__(self, min_length: int = 16) -> None:
        super().__init__(min_length)

    def validate(self, password: str, user: Any = None) -> None:
        if getattr(user, "rol", None) == Gebruiker.Rol.LERAAR:
            super().validate(password, user)

    def get_error_message(self) -> str:
        tekst = _(
            "Voor het leraarsaccount is dit wachtwoord te kort: gebruik minstens %(n)d tekens."
        )
        return tekst % {"n": self.min_length}

    def get_help_text(self) -> str:
        return _("Voor het leraarsaccount minstens %(n)d tekens.") % {"n": self.min_length}
