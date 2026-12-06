from datetime import date

from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from reciteren.models import MAX_AANTAL, Logregel


class LogregelFormulier(forms.ModelForm):
    datum = forms.DateField(
        label=_("Datum"),
        # Een datumveld in de browser wil en geeft JJJJ-MM-DD, welke taal er ook staat.
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    aantal = forms.IntegerField(label=_("Aantal keer"), min_value=1, max_value=MAX_AANTAL)

    class Meta:
        model = Logregel
        fields = ["datum", "aantal", "notitie"]
        labels = {"notitie": _("Notitie (mag leeg blijven)")}
        widgets = {"notitie": forms.Textarea(attrs={"rows": 3})}

    def clean_datum(self) -> date:
        datum = self.cleaned_data["datum"]
        if datum > timezone.localdate():
            raise forms.ValidationError(_("Een datum in de toekomst kan niet."))
        return datum
