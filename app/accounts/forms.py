"""Formulieren voor accounts."""

from django import forms
from django.utils.translation import gettext_lazy as _


class InlogFormulier(forms.Form):
    email = forms.EmailField(
        label=_("E-mailadres"), widget=forms.EmailInput(attrs={"autocomplete": "username"})
    )
    wachtwoord = forms.CharField(
        label=_("Wachtwoord"),
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )
    blijven = forms.BooleanField(label=_("Ingelogd blijven (14 dagen)"), required=False)

    def clean_email(self) -> str:
        return self.cleaned_data["email"].lower()
