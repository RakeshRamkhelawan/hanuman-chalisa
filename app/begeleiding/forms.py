from typing import Any

from django import forms
from django.utils.translation import gettext_lazy as _

from accounts.models import Gebruiker, Uitnodiging
from begeleiding.models import Notitie, Opdracht, Reactie
from feedback.models import Feedback
from inhoud.models import Vers
from leerpad.views import STATIONS


class _VersOpNaam(forms.ModelChoiceField):
    def label_from_instance(self, obj: Vers) -> str:
        return obj.naam  # niet de code (__str__)


class OpdrachtFormulier(forms.ModelForm):
    """FR-OPD-01: een vers of station, een toelichting en een streefdatum."""

    vers = _VersOpNaam(
        queryset=Vers.objects.order_by("volgorde"),
        required=False,
        empty_label=_("Geen vers"),
        label=_("Vers"),
    )
    station = forms.TypedChoiceField(
        choices=[("", _("Geen station"))]
        + [(n, _("Station %(n)s: %(thema)s") % {"n": n, "thema": t}) for n, t in STATIONS.items()],
        coerce=int,
        empty_value=None,
        required=False,
        label=_("Station"),
    )

    class Meta:
        model = Opdracht
        fields = ["vers", "station", "toelichting", "streefdatum"]
        labels = {"toelichting": _("Toelichting"), "streefdatum": _("Streefdatum")}
        widgets = {
            "toelichting": forms.Textarea(attrs={"rows": 3}),
            "streefdatum": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }


class ReactieFormulier(forms.ModelForm):
    """FR-OPD-03. Zonder hulptekst: er staan er meerdere op één pagina (één id per hulptekst)."""

    class Meta:
        model = Reactie
        fields = ["tekst"]
        labels = {"tekst": _("Jouw reactie")}
        widgets = {"tekst": forms.Textarea(attrs={"rows": 3})}


class FeedbackStatusFormulier(forms.ModelForm):
    """FR-FBK-02: verwerkt of niet verwerkt, met een korte notitie."""

    class Meta:
        model = Feedback
        fields = ["status", "notitie_leraar"]
        labels = {"status": _("Status"), "notitie_leraar": _("Notitie")}


class NotitieFormulier(forms.ModelForm):
    class Meta:
        model = Notitie
        fields = ["tekst"]
        labels = {"tekst": _("Nieuwe notitie")}
        help_texts = {"tekst": _("Alleen leraren zien dit, nooit de student.")}
        widgets = {"tekst": forms.Textarea(attrs={"rows": 4, "aria-describedby": "hulp_tekst"})}


class _OpNaam(forms.ModelChoiceField):
    def label_from_instance(self, obj: Gebruiker) -> str:
        return obj.naam  # niet het e-mailadres (__str__)


class BegeleiderFormulier(forms.Form):
    """FR-LER-07: leeg = de beheerder."""

    begeleider = _OpNaam(
        queryset=Gebruiker.objects.filter(
            rol__in=[Gebruiker.Rol.LERAAR, Gebruiker.Rol.BEHEERDER]
        ).order_by("naam"),
        required=False,
        empty_label=_("Geen eigen leraar (de beheerder)"),
        label=_("Begeleider"),
    )


class UitnodigenFormulier(forms.ModelForm):
    """FR-LER-09, ADR 0041: een student of leraar uitnodigen; nooit een beheerder."""

    begeleider = _OpNaam(
        queryset=Gebruiker.objects.filter(rol=Gebruiker.Rol.LERAAR).order_by("naam"),
        required=False,
        empty_label=_("Jij (de beheerder)"),
        label=_("Leraar van de student"),
        help_text=_("Alleen voor een student."),
        widget=forms.Select(attrs={"aria-describedby": "hulp_begeleider"}),
    )

    class Meta:
        model = Uitnodiging
        fields = ["naam", "email", "rol", "begeleider"]
        labels = {"naam": _("Naam"), "email": _("E-mailadres"), "rol": _("Rol")}

    def clean_email(self) -> str:
        email = self.cleaned_data["email"].lower()
        if Gebruiker.objects.filter(email=email).exists():
            raise forms.ValidationError(_("Er is al een account met dit e-mailadres."))
        return email

    def clean(self) -> dict[str, Any]:
        gegevens = super().clean() or self.cleaned_data
        if gegevens.get("rol") == Uitnodiging.Rol.LERAAR:
            gegevens["begeleider"] = None  # een leraar heeft geen begeleider
        return gegevens


class GegevensFormulier(forms.Form):
    """FR-LER-10: naam meteen; een nieuw e-mailadres pas na de link in de mail (FR-ACC-07)."""

    naam = forms.CharField(label=_("Naam"), max_length=80)
    email = forms.EmailField(label=_("E-mailadres"), max_length=254)

    def __init__(self, gebruiker: Gebruiker, *args: Any, **kwargs: Any) -> None:
        self.gebruiker = gebruiker
        super().__init__(*args, **kwargs)

    def clean_email(self) -> str:
        email = self.cleaned_data["email"].lower()
        if Gebruiker.objects.filter(email=email).exclude(pk=self.gebruiker.pk).exists():
            raise forms.ValidationError(_("Er is al een account met dit e-mailadres."))
        return email
