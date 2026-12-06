"""Inloggen, uitloggen en Mijn pad (FR-ACC-03/04, SEC-AUT-03/07/11, SEC-SES-01 t/m 05)."""

import time

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST

from accounts import afremmen
from accounts.forms import InlogFormulier
from kern.logboek import klant_ip

# FR-ACC-06, SEC-AUT-07: dezelfde melding voor een onbekend adres en een fout wachtwoord.
ONJUIST = gettext_lazy("Dit e-mailadres en wachtwoord horen niet bij elkaar.")


def _verder(request: HttpRequest) -> str:
    volgende = request.POST.get("next") or request.GET.get("next") or ""
    veilig = url_has_allowed_host_and_scheme(volgende, {request.get_host()}, request.is_secure())
    return volgende if veilig else "pad"


@sensitive_post_parameters("wachtwoord")
@csrf_protect
@never_cache
def inloggen(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("pad")
    formulier = InlogFormulier(request.POST or None)
    status = 200
    if request.method == "POST" and formulier.is_valid():
        email, ip = formulier.cleaned_data["email"], klant_ip(request)
        if wacht := afremmen.wachttijd(email, ip):
            formulier.add_error(
                None, _("Te veel pogingen. Probeer het over %(n)s seconden opnieuw.") % {"n": wacht}
            )
            status = 429
        elif (
            gebruiker := authenticate(
                request, username=email, password=formulier.cleaned_data["wachtwoord"]
            )
        ) is None:
            afremmen.fout(email, ip)
            formulier.add_error(None, ONJUIST)
        elif not gebruiker.email_bevestigd:
            formulier.add_error(
                None, _("Bevestig eerst je e-mailadres met de link uit de mail die we je stuurden.")
            )
        else:
            afremmen.gelukt(email)
            login(request, gebruiker)  # nieuwe sessie-ID (SEC-SES-02)
            blijven = formulier.cleaned_data["blijven"]
            request.session.update(
                {"ingelogd": time.time(), "actief": time.time(), "blijven": blijven}
            )
            # Met "ingelogd blijven" een cookie van 14 dagen, anders tot de browser sluit.
            request.session.set_expiry(None if blijven else 0)
            return redirect(_verder(request))
    context = {
        "formulier": formulier,
        "uitgelogd": "uitgelogd" in request.GET,
        "next": _verder(request),
    }
    return render(request, "accounts/inloggen.html", context, status=status)


@require_POST
def uitloggen(request: HttpRequest) -> HttpResponse:
    logout(request)  # wist de sessie ook op de server (SEC-SES-05)
    return redirect("/inloggen/?uitgelogd")


@login_required
def pad(request: HttpRequest) -> HttpResponse:
    # shortcut: plekhouder tot Mijn pad in stap 6; de rechten per rol komen met kern.rechten (#29).
    if not request.user.email_bevestigd:  # type: ignore[union-attr]
        logout(request)
        return redirect("inloggen")
    return render(request, "accounts/pad.html")
