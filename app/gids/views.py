"""De gids bij een vers en de toestemming ervoor (FR-GDS-01/02/06/08/09, FR-PRV-04, E7 §6).

Het gesprek wordt altijd opgezocht met de ingelogde student: een gesprek van een ander bestaat
hier niet. Alles werkt zonder JavaScript; met HTMX vervangt een vraag alleen het gesprek.
"""

from django import forms
from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.cache import patch_vary_headers
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST

from accounts.models import Gebruiker
from gids.models import Gesprek
from gids.vraag import Geweigerd, Onbereikbaar, stel_vraag
from inhoud.models import Vers
from kern.rechten import ingelogd


class VraagFormulier(forms.Form):
    # Geen max_length: de lengte toetst stel_vraag, in de volgorde van SEC-GDS-01.
    vraag = forms.CharField(
        label=_("Je vraag"),
        widget=forms.Textarea(
            attrs={
                "rows": 4,
                "maxlength": settings.GIDS_MAX_VRAAG_TEKENS,
                "aria-describedby": "gids-tip",
            }
        ),
    )


@ingelogd
def gids(request: HttpRequest, code: str) -> HttpResponse:
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
    vers = get_object_or_404(Vers, code=code)
    if gebruiker.gids_toestemming_op is None:
        if request.method == "POST" and "toestemming" in request.POST:
            gebruiker.gids_toestemming_op = timezone.now()
            gebruiker.save(update_fields=["gids_toestemming_op", "gewijzigd"])
            return redirect("gids", code=code)
        return render(request, "gids/toestemming.html", {"vers": vers})
    formulier = VraagFormulier(request.POST or None)
    melding, status = None, 200
    if request.method == "POST" and formulier.is_valid():
        try:
            stel_vraag(gebruiker, vers, formulier.cleaned_data["vraag"])
        except Onbereikbaar as fout:
            melding, status = str(fout), 503
        except Geweigerd as fout:
            melding, status = str(fout), 400
        else:
            if request.headers.get("HX-Request") != "true":
                return redirect(reverse("gids", args=[code]) + "#laatste")
            formulier = VraagFormulier()
    gesprek = Gesprek.objects.filter(gebruiker=gebruiker, vers=vers).first()
    context = {
        "vers": vers,
        "berichten": gesprek.berichten.all() if gesprek else [],
        "formulier": formulier,
        "melding": melding,
    }
    if request.headers.get("HX-Request") == "true" and request.method == "POST":
        # htmx vervangt bij een foutstatus niets; de melding staat in het gesprek zelf.
        return render(request, "gids/_deel.html", context)
    antwoord = render(request, "gids/gesprek.html", context, status=status)
    patch_vary_headers(antwoord, ["HX-Request"])
    return antwoord


@ingelogd
@require_POST
def intrekken(request: HttpRequest) -> HttpResponse:
    """FR-GDS-02, FR-PRV-04: toestemming intrekken in Mijn account; met het vinkje ook alle
    gesprekken weg. Zonder toestemming kunnen de gesprekken nog apart weg."""
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
    had_toestemming = gebruiker.gids_toestemming_op is not None
    if had_toestemming:
        gebruiker.gids_toestemming_op = None
        gebruiker.save(update_fields=["gids_toestemming_op", "gewijzigd"])
    if request.POST.get("wissen") or not had_toestemming:
        gebruiker.gids_gesprekken.all().delete()
        return redirect("/account/?gids_gewist#gids")
    return redirect("/account/?gids_ingetrokken#gids")
