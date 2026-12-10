"""Formulieren voor accounts."""

from typing import Any

from django import forms
from django.contrib.auth import password_validation
from django.utils.translation import gettext_lazy as _

from accounts.models import Gebruiker

VINKJE_NODIG = _("Zonder dit vinkje kunnen we geen account maken.")


class InlogFormulier(forms.Form):
    email = forms.EmailField(
        label=_("E-mailadres"), widget=forms.EmailInput(attrs={"autocomplete": "username"})
    )
    wachtwoord = forms.CharField(
        label=_("Wachtwoord"),
        strip=False,
        max_length=128,  # zo lang mag een nieuw wachtwoord; Argon2 krijgt geen megabytes
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )
    blijven = forms.BooleanField(label=_("Ingelogd blijven (14 dagen)"), required=False)

    def clean_email(self) -> str:
        return self.cleaned_data["email"].lower()


class AanmeldFormulier(forms.Form):
    """FR-ACC-01/02/12, SEC-AUT-01. Bewust geen ModelForm: die meldt een bestaand e-mailadres,
    en dat mag de aanmeldpagina niet verraden (FR-ACC-06). Een rol kan niet mee (FR-ACC-10)."""

    naam = forms.CharField(
        label=_("Naam"),
        max_length=80,
        help_text=_("Een roepnaam is genoeg."),
        widget=forms.TextInput(
            attrs={"autocomplete": "given-name", "aria-describedby": "hulp_naam"}
        ),
    )
    email = forms.EmailField(
        label=_("E-mailadres"),
        max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )
    wachtwoord = forms.CharField(
        label=_("Wachtwoord"),
        strip=False,
        max_length=128,
        help_text=_(
            "Minstens 12 tekens, zonder “hanuman” of “chalisa”. "
            "Een zin van een paar woorden werkt goed."
        ),
        widget=forms.PasswordInput(
            attrs={"autocomplete": "new-password", "aria-describedby": "hulp_wachtwoord"}
        ),
    )
    herkomst = forms.ChoiceField(
        label=_("Hoe kwam je bij ons?"),
        choices=[("", _("Kies er een")), *Gebruiker.Herkomst.choices],
    )
    leeftijd = forms.BooleanField(
        label=_("Ik ben 16 jaar of ouder."), error_messages={"required": VINKJE_NODIG}
    )
    toestemming = forms.BooleanField(
        label=_("Ik geef toestemming dat mijn voortgang en reflecties worden opgeslagen."),
        error_messages={"required": VINKJE_NODIG},
    )
    # Lokveld (FR-ACC-12): onzichtbaar voor mensen, bots vullen het in.
    website = forms.CharField(
        label=_("Laat dit veld leeg"),
        required=False,
        max_length=200,
        widget=forms.TextInput(attrs={"tabindex": "-1", "autocomplete": "off"}),
    )

    def clean_email(self) -> str:
        return self.cleaned_data["email"].lower()

    def clean_wachtwoord(self) -> str:
        wachtwoord = self.cleaned_data["wachtwoord"]
        password_validation.validate_password(wachtwoord)
        return wachtwoord


class AdresFormulier(forms.Form):
    email = forms.EmailField(
        label=_("E-mailadres"),
        max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )

    def clean_email(self) -> str:
        return self.cleaned_data["email"].lower()


class NieuwWachtwoordFormulier(forms.Form):
    wachtwoord = forms.CharField(
        label=_("Nieuw wachtwoord"),
        strip=False,
        max_length=128,
        help_text=_(
            "Minstens 12 tekens, zonder “hanuman” of “chalisa”. "
            "Een zin van een paar woorden werkt goed."
        ),
        widget=forms.PasswordInput(
            attrs={"autocomplete": "new-password", "aria-describedby": "hulp_wachtwoord"}
        ),
    )

    def __init__(self, gebruiker: Gebruiker, *args: Any, **kwargs: Any) -> None:
        self.gebruiker = gebruiker
        super().__init__(*args, **kwargs)
        if gebruiker.is_leraar:  # SEC-AUT-09
            self.fields["wachtwoord"].help_text = _(
                "Minstens 16 tekens, zonder “hanuman” of “chalisa”. "
                "Een zin van een paar woorden werkt goed."
            )

    def clean_wachtwoord(self) -> str:
        wachtwoord = self.cleaned_data["wachtwoord"]
        password_validation.validate_password(wachtwoord, self.gebruiker)
        return wachtwoord


class UitnodigingFormulier(NieuwWachtwoordFormulier):
    """FR-LER-09: wie is uitgenodigd, kiest zelf het wachtwoord en geeft zelf 16+ en toestemming
    (FR-ACC-02). Het wachtwoord toetst op de rol uit de uitnodiging (SEC-AUT-09)."""

    herkomst = AanmeldFormulier.base_fields["herkomst"]
    leeftijd = AanmeldFormulier.base_fields["leeftijd"]
    toestemming = AanmeldFormulier.base_fields["toestemming"]

    def __init__(self, gebruiker: Gebruiker, *args: Any, **kwargs: Any) -> None:
        super().__init__(gebruiker, *args, **kwargs)
        self.fields["wachtwoord"].label = _("Kies een wachtwoord")


class CodeFormulier(forms.Form):
    """Tweestapsverificatie: een code uit de app of een herstelcode (FR-ACC-08)."""

    code = forms.CharField(
        label=_("Code"),
        max_length=40,  # herstelcode: 28 tekens plus streepjes (#152)
        widget=forms.TextInput(
            attrs={"autocomplete": "one-time-code", "aria-describedby": "hulp_code"}
        ),
    )


class WachtwoordFormulier(forms.Form):
    wachtwoord = forms.CharField(
        label=_("Wachtwoord"),
        strip=False,
        max_length=128,  # zo lang mag een nieuw wachtwoord; Argon2 krijgt geen megabytes
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )


class TweestapFormulier(CodeFormulier, WachtwoordFormulier):
    """Tweestap aan- of uitzetten: een code én het wachtwoord, zodat wie een sessie overneemt de
    eigenaar niet buitensluit (ASVS V7.5.1, #152). Daarna naar keuze andere apparaten uit (V7.4.3).
    """

    andere_uitloggen = forms.BooleanField(
        label=_("Log ook uit op mijn andere apparaten"), required=False, initial=True
    )


class NaamFormulier(forms.Form):
    naam = forms.CharField(
        label=_("Naam"),
        max_length=80,
        widget=forms.TextInput(attrs={"autocomplete": "given-name"}),
    )


HUIDIG = forms.CharField(
    label=_("Huidig wachtwoord"),
    strip=False,
    max_length=128,
    widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
)


class WachtwoordWijzigenFormulier(NieuwWachtwoordFormulier):
    """SEC-AUT-08: eerst het huidige wachtwoord; het nieuwe volgt de regels van aanmelden. Of het
    huidige klopt, toetst de view: die remt foute pogingen af."""

    huidig = HUIDIG
    field_order = ["huidig", "wachtwoord"]


class EmailWijzigenFormulier(AdresFormulier):
    email = forms.EmailField(
        label=_("Nieuw e-mailadres"),
        max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )
    huidig = HUIDIG
