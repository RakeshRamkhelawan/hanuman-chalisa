from django import forms
from django.utils.translation import gettext_lazy as _

from accounts.models import Gebruiker
from begeleiding.models import Notitie
from feedback.models import Feedback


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
