"""Aanmelden, inloggen, uitloggen en Mijn pad (FR-ACC-01 t/m 06/12, SEC-AUT, SEC-SES-01 t/m 05)."""

import time
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST

from accounts import afremmen
from accounts.forms import AanmeldFormulier, InlogFormulier
from accounts.models import Gebruiker, Token
from kern.logboek import klant_ip
from meldingen.mail import zet_klaar

# FR-ACC-06, SEC-AUT-07: dezelfde melding voor een onbekend adres en een fout wachtwoord.
ONJUIST = gettext_lazy("Dit e-mailadres en wachtwoord horen niet bij elkaar.")


def _verder(request: HttpRequest) -> str:
    volgende = request.POST.get("next") or request.GET.get("next") or ""
    veilig = url_has_allowed_host_and_scheme(volgende, {request.get_host()}, request.is_secure())
    return volgende if veilig else "pad"


@sensitive_post_parameters("wachtwoord")
@csrf_protect
@never_cache
def aanmelden(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("pad")
    formulier = AanmeldFormulier(request.POST or None)
    status = 200
    if request.method == "POST" and formulier.is_valid():
        gegevens = formulier.cleaned_data
        if not afremmen.aanmelden(klant_ip(request)):
            formulier.add_error(
                None, _("Er zijn vanaf dit adres te veel aanmeldingen. Probeer het over een uur.")
            )
            status = 429
        else:
            if not gegevens["website"]:  # een ingevuld lokveld: een bot, geen account (FR-ACC-12)
                _maak_account(request, gegevens)
            # Altijd dezelfde vervolgpagina, ook bij een bestaand adres (FR-ACC-06).
            return redirect("aanmelden_verstuurd")
    return render(request, "accounts/aanmelden.html", {"formulier": formulier}, status=status)


def _maak_account(request: HttpRequest, gegevens: dict) -> None:
    email, nu = gegevens["email"], timezone.now()
    try:
        # Het e-mailadres is uniek: bestaat het al, dan faalt het opslaan. Zo kost een bestaand
        # adres net zoveel tijd (het wachtwoord wordt ook dan gehasht) en verraadt niets het.
        with transaction.atomic():
            gebruiker = Gebruiker.objects.create_user(
                email=email,
                wachtwoord=gegevens["wachtwoord"],
                naam=gegevens["naam"],
                herkomst=gegevens["herkomst"],
                leeftijd_bevestigd=True,
                toestemming_op=nu,
                toestemming_versie=settings.PRIVACY_VERSIE,
            )
            ruw = Token.maak(gebruiker, Token.Soort.BEVESTIGEN, timedelta(hours=24))
            # shortcut: het pad /bevestigen/ krijgt zijn view in #23; dan reverse("bevestigen").
            link = request.build_absolute_uri(f"/bevestigen/{ruw}/")
            zet_klaar(email, "bevestigen", naam=gebruiker.naam, link=link)
    except IntegrityError:
        zet_klaar(email, "al_aangemeld", link=request.build_absolute_uri(reverse("inloggen")))


def aanmelden_verstuurd(request: HttpRequest) -> HttpResponse:
    return render(request, "accounts/aanmelden_verstuurd.html")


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
