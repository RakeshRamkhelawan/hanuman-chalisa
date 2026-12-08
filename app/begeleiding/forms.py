from django import forms
from django.utils.translation import gettext_lazy as _

from accounts.models import Gebruiker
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
