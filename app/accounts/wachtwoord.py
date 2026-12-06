"""Wachtwoordregels (SEC-AUT-01)."""

from django.contrib.auth.password_validation import MinimumLengthValidator
from django.utils.translation import gettext as _


class MinimaleLengte(MinimumLengthValidator):
    """Django 5.2 heeft geen Nederlandse tekst voor deze melding; anders zag de student Engels."""

    def get_error_message(self) -> str:
        return _("Dit wachtwoord is te kort: gebruik minstens %(n)d tekens.") % {
            "n": self.min_length
        }

    def get_help_text(self) -> str:
        return _("Gebruik minstens %(n)d tekens.") % {"n": self.min_length}
