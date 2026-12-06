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
from accounts.forms import (
    AanmeldFormulier,
    AdresFormulier,
    InlogFormulier,
    NieuwWachtwoordFormulier,
)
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
            _stuur_bevestiging(request, gebruiker)
    except IntegrityError:
        zet_klaar(email, "al_aangemeld", link=request.build_absolute_uri(reverse("inloggen")))


def aanmelden_verstuurd(request: HttpRequest) -> HttpResponse:
    return render(request, "accounts/aanmelden_verstuurd.html")


def _stuur_bevestiging(request: HttpRequest, gebruiker: Gebruiker) -> None:
    """Een nieuwe link van 24 uur (FR-ACC-03); een oudere, ongebruikte link vervalt."""
    gebruiker.tokens.filter(soort=Token.Soort.BEVESTIGEN, gebruikt_op__isnull=True).delete()
    ruw = Token.maak(gebruiker, Token.Soort.BEVESTIGEN, timedelta(hours=24))
    link = request.build_absolute_uri(reverse("bevestig", args=[ruw]))
    zet_klaar(gebruiker.email, "bevestigen", naam=gebruiker.naam, link=link)


@csrf_protect
@never_cache
def bevestig(request: HttpRequest, token: str) -> HttpResponse:
    """Openen toont een knop; pas de knop bevestigt (E7: geen wijzigingen via GET). Zo gebruikt
    een mailprogramma dat links vooraf opent de link niet op (SEC-AUT-06)."""
    gevonden = Token.geldig(token, Token.Soort.BEVESTIGEN)
    if request.method == "POST" and gevonden:
        nu = timezone.now()
        with transaction.atomic():
            gevonden.gebruikt_op = nu
            gevonden.save(update_fields=["gebruikt_op", "gewijzigd"])
            Gebruiker.objects.filter(pk=gevonden.gebruiker_id, email_bevestigd__isnull=True).update(
                email_bevestigd=nu, gewijzigd=nu
            )
        return redirect("/inloggen/?bevestigd")
    return render(request, "accounts/bevestig.html", {"geldig": gevonden is not None})


@csrf_protect
@never_cache
def bevestig_opnieuw(request: HttpRequest) -> HttpResponse:
    formulier = AdresFormulier(request.POST or None)
    status = 200
    if request.method == "POST" and formulier.is_valid():
        email = formulier.cleaned_data["email"]
        if not afremmen.per_adres("opnieuw", email, klant_ip(request)):
            formulier.add_error(None, _("Te veel aanvragen. Probeer het over een uur opnieuw."))
            status = 429
        else:
            gebruiker = Gebruiker.objects.filter(
                email=email, email_bevestigd__isnull=True, geblokkeerd=False
            ).first()
            if gebruiker:
                _stuur_bevestiging(request, gebruiker)
            # Dezelfde vervolgpagina, of er nu een onbevestigd account is of niet (FR-ACC-06).
            return redirect("aanmelden_verstuurd")
    return render(
        request, "accounts/bevestig_opnieuw.html", {"formulier": formulier}, status=status
    )


@sensitive_post_parameters("wachtwoord")
@csrf_protect
@never_cache
def inloggen(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("pad")
    formulier = InlogFormulier(request.POST or None)
    status, onbevestigd = 200, False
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
            onbevestigd = True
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
        "bevestigd": "bevestigd" in request.GET,
        "gewijzigd": "gewijzigd" in request.GET,
        "onbevestigd": onbevestigd,
        "next": _verder(request),
    }
    return render(request, "accounts/inloggen.html", context, status=status)


@csrf_protect
@never_cache
def wachtwoord_vergeten(request: HttpRequest) -> HttpResponse:
    formulier = AdresFormulier(request.POST or None)
    status = 200
    if request.method == "POST" and formulier.is_valid():
        email = formulier.cleaned_data["email"]
        if not afremmen.per_adres("herstel", email, klant_ip(request)):
            formulier.add_error(None, _("Te veel aanvragen. Probeer het over een uur opnieuw."))
            status = 429
        else:
            if gebruiker := Gebruiker.objects.filter(email=email, geblokkeerd=False).first():
                _stuur_herstel(request, gebruiker)
            # Dezelfde melding, of er nu een account is of niet (FR-ACC-06).
            return redirect("/wachtwoord/vergeten/?verstuurd")
    context = {"formulier": formulier, "verstuurd": "verstuurd" in request.GET}
    return render(request, "accounts/wachtwoord_vergeten.html", context, status=status)


def _stuur_herstel(request: HttpRequest, gebruiker: Gebruiker) -> None:
    """Een herstellink van 1 uur (FR-ACC-05); een oudere, ongebruikte link vervalt."""
    gebruiker.tokens.filter(soort=Token.Soort.HERSTELLEN, gebruikt_op__isnull=True).delete()
    ruw = Token.maak(gebruiker, Token.Soort.HERSTELLEN, timedelta(hours=1))
    link = request.build_absolute_uri(reverse("wachtwoord_nieuw", args=[ruw]))
    zet_klaar(gebruiker.email, "wachtwoord_herstel", naam=gebruiker.naam, link=link)


@sensitive_post_parameters("wachtwoord")
@csrf_protect
@never_cache
def wachtwoord_nieuw(request: HttpRequest, token: str) -> HttpResponse:
    gevonden = Token.geldig(token, Token.Soort.HERSTELLEN)
    if gevonden is None:
        return render(request, "accounts/wachtwoord_nieuw.html", {"geldig": False})
    gebruiker = gevonden.gebruiker
    formulier = NieuwWachtwoordFormulier(gebruiker, request.POST or None)
    if request.method == "POST" and formulier.is_valid():
        nu = timezone.now()
        with transaction.atomic():
            gevonden.gebruikt_op = nu
            gevonden.save(update_fields=["gebruikt_op", "gewijzigd"])
            # Een ander wachtwoord laat alle sessies vervallen (get_session_auth_hash, SEC-SES-05).
            gebruiker.set_password(formulier.cleaned_data["wachtwoord"])
            # De link kwam aan op dit adres; daarmee is het ook bevestigd.
            gebruiker.email_bevestigd = gebruiker.email_bevestigd or nu
            gebruiker.save()
        afremmen.gelukt(gebruiker.email)  # een blokkade door foute pogingen vervalt
        return redirect("/inloggen/?gewijzigd")
    context = {"geldig": True, "formulier": formulier}
    return render(request, "accounts/wachtwoord_nieuw.html", context)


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
