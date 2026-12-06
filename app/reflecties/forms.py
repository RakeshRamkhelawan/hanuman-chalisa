from django import forms
from django.utils.translation import gettext_lazy as _

from reflecties.models import Reflectie


class ReflectieFormulier(forms.ModelForm):
    class Meta:
        model = Reflectie
        fields = ["tekst"]
        labels = {"tekst": _("Je reflectie")}
        help_texts = {"tekst": _("Hooguit 5.000 tekens. Alleen jij ziet hem, tot je hem deelt.")}
        widgets = {"tekst": forms.Textarea(attrs={"rows": 6, "aria-describedby": "hulp_tekst"})}
