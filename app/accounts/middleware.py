"""Hoe lang een sessie geldig blijft (SEC-SES-03/04). De browser bewaart de cookie; deze
middleware beslist op de server, en logt uit zodra een grens voorbij is."""

import time
from collections.abc import Callable

from django.conf import settings
from django.contrib.auth import logout
from django.http import HttpRequest, HttpResponse
from django.utils.cache import add_never_cache_headers

from accounts import apparaat
from accounts.models import Gebruiker

DAG = 24 * 3600


def grenzen(gebruiker: Gebruiker, blijven: bool) -> tuple[int, int]:
    """(seconden zonder activiteit, seconden in totaal)."""
    if gebruiker.is_leraar:
        return 30 * 60, 8 * 3600  # SEC-SES-04
    return (14 * DAG if blijven else 2 * 3600), 14 * DAG  # SEC-SES-03


def sessieduur(
    get_response: Callable[[HttpRequest], HttpResponse],
) -> Callable[[HttpRequest], HttpResponse]:
    def middleware(request: HttpRequest) -> HttpResponse:
        if request.user.is_authenticated:
            sessie, nu = request.session, time.time()
            stil, totaal = grenzen(request.user, sessie.get("blijven", False))
            if nu - sessie.get("actief", 0) > stil or nu - sessie.get("ingelogd", 0) > totaal:
                logout(request)
            elif nu - sessie.get("actief", 0) > 60:
                # Hooguit eens per minuut wegschrijven (NFR-PRF-06); de grens wordt zo hooguit
                # een minuut korter, nooit langer.
                sessie["actief"] = nu
        antwoord = get_response(request)
        if request.user.is_authenticated:
            # Geen kopie van een ingelogde pagina in de browsercache (ASVS V14.3.2, #54).
            add_never_cache_headers(antwoord)
        return antwoord

    return middleware


def apparaatcookie(
    get_response: Callable[[HttpRequest], HttpResponse],
) -> Callable[[HttpRequest], HttpResponse]:
    """Zet het apparaatkenmerk dat accounts.apparaat bij een inlog van de leraar koos (FR-ACC-11);
    een signaal kan zelf niets op het antwoord zetten."""

    def middleware(request: HttpRequest) -> HttpResponse:
        antwoord = get_response(request)
        if kenmerk := getattr(request, "apparaat_kenmerk", None):
            antwoord.set_cookie(
                apparaat.cookienaam(),
                kenmerk,
                max_age=apparaat.BEWAREN,
                secure=settings.SESSION_COOKIE_SECURE,
                httponly=True,
                samesite="Lax",
            )
        return antwoord

    return middleware
