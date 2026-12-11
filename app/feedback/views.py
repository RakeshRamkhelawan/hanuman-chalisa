"""Feedback geven, bij een vers of algemeen (FR-FBK-01, E7 §6). De leraar krijgt een mail met
de naam van de student en een link, zonder de tekst (FR-MAIL-03)."""

from datetime import timedelta

from django import forms
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import urlencode
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from accounts.models import Gebruiker
from feedback.models import Feedback
from inhoud.models import Vers
from kern.rechten import ingelogd
from meldingen.mail import aan_begeleider_en_beheerder

PER_DAG = 10  # tegen misbruik: meer feedback per student per 24 uur gaat niet weg


class FeedbackFormulier(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ["tekst"]
        labels = {"tekst": gettext_lazy("Je feedback")}
        help_texts = {
            "tekst": gettext_lazy(
                "Hooguit 2.000 tekens. Alleen je leraar en de beheerder lezen het."
            )
        }
        widgets = {"tekst": forms.Textarea(attrs={"rows": 6, "aria-describedby": "hulp_tekst"})}


@ingelogd
def feedback(request: HttpRequest) -> HttpResponse:
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
    code = request.POST.get("vers") or request.GET.get("vers")
    vers = Vers.objects.filter(code=code).first() if code else None
    formulier = FeedbackFormulier(request.POST or None)
    status = 200
    if request.method == "POST" and formulier.is_valid():
        dag = timezone.now() - timedelta(days=1)
        if gebruiker.feedback.filter(aangemaakt__gte=dag).count() >= PER_DAG:
            melding = _("Je hebt vandaag al veel feedback gegeven. Probeer het morgen opnieuw.")
            formulier.add_error(None, melding)
            status = 429
        else:
            formulier.instance.gebruiker = gebruiker
            formulier.instance.vers = vers
            nieuw = formulier.save()
            link = request.build_absolute_uri(reverse("leraar_feedback")) + f"#feedback-{nieuw.pk}"
            aan_begeleider_en_beheerder(
                gebruiker, "nieuwe_feedback", naam=gebruiker.naam, link=link
            )
            terug = {"vers": vers.code} if vers else {}
            return redirect(f"/feedback/?{urlencode({'verstuurd': '', **terug})}")
    context = {"formulier": formulier, "vers": vers, "verstuurd": "verstuurd" in request.GET}
    return render(request, "feedback/feedback.html", context, status=status)
