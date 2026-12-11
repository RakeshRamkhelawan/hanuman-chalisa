"""Mijn gegevens downloaden en het account verwijderen (FR-PRV-01/02, ADR 0008)."""

import json

from django.contrib.auth import logout
from django.core.serializers.json import DjangoJSONEncoder
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters

from accounts import afremmen
from accounts.forms import WachtwoordFormulier
from accounts.models import Gebruiker
from accounts.views import ONJUIST_WACHTWOORD
from kern.logboek import klant_ip
from kern.rechten import ingelogd
from privacy.gegevens import gegevens, verwijder

NAMEN = {
    "last_login": "laatst ingelogd",
    "begeleider__naam": "leraar",
    "schrijver__naam": "leraar",
    "vers__code": "vers",
    "reflectie__vers__code": "vers",
    "gesprek__vers__code": "vers",
    "oefenvraag__vraag": "vraag",
    "woord__woord": "woord",
}


def _naam(veld: str) -> str:
    return NAMEN.get(veld, veld.replace("_", " "))


@ingelogd
@never_cache
def overzicht(request: HttpRequest) -> HttpResponse:
    """FR-PRV-01: dezelfde gegevens als de download, leesbaar per onderdeel."""
    alles = gegevens(request.user)  # type: ignore[arg-type]  # ingelogd
    account = [(_naam(k), v) for k, v in alles.pop("account").items()]
    # Elke waarde met haar kolomnaam: op de telefoon staat die naam vóór de waarde.
    onderdelen = [
        (
            naam,
            [_naam(k) for k in rijen[0]] if rijen else [],
            [[(_naam(k), v) for k, v in r.items()] for r in rijen],
        )
        for naam, rijen in alles.items()
    ]
    context = {"account": account, "onderdelen": onderdelen}
    return render(request, "privacy/gegevens.html", context)


@ingelogd
@never_cache
def downloaden(request: HttpRequest) -> HttpResponse:
    """FR-PRV-01: alles als één JSON-bestand."""
    alles = gegevens(request.user)  # type: ignore[arg-type]  # ingelogd
    inhoud = json.dumps(alles, cls=DjangoJSONEncoder, ensure_ascii=False, indent=2)
    # Nooit als HTML te lezen, ook niet als iemand het bestand in een browser opent (ZAP, #54).
    inhoud = inhoud.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    antwoord = HttpResponse(inhoud, content_type="application/json; charset=utf-8")
    antwoord["Content-Disposition"] = 'attachment; filename="hanumanchalisa-mijn-gegevens.json"'
    return antwoord


@sensitive_post_parameters("wachtwoord")
@ingelogd
@csrf_protect
@never_cache
def verwijderen(request: HttpRequest) -> HttpResponse:
    """FR-PRV-02: na het wachtwoord direct alles weg. Alleen voor studenten: een leraars- of
    beheerdersaccount verdwijnt via de beheerder, anders blijven studenten zonder leraar achter."""
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
    formulier = WachtwoordFormulier(request.POST or None)
    status = 200
    if request.method == "POST" and gebruiker.rol == Gebruiker.Rol.STUDENT:
        email, ip = gebruiker.email, klant_ip(request)
        if wacht := afremmen.wachttijd(email, ip):
            melding = _("Te veel pogingen. Probeer het over %(n)s seconden opnieuw.") % {"n": wacht}
            formulier.add_error(None, melding)
            status = 429
        elif formulier.is_valid() and gebruiker.check_password(
            formulier.cleaned_data["wachtwoord"]
        ):
            logout(request)
            verwijder(gebruiker, reden="zelf")
            return render(request, "privacy/verwijderd.html")
        else:
            afremmen.fout(email, ip)
            formulier.add_error("wachtwoord", ONJUIST_WACHTWOORD)
    context = {"formulier": formulier, "student": gebruiker.rol == Gebruiker.Rol.STUDENT}
    return render(request, "privacy/verwijderen.html", context, status=status)
