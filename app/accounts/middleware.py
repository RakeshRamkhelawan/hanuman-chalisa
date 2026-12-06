"""Hoe lang een sessie geldig blijft (SEC-SES-03/04). De browser bewaart de cookie; deze
middleware beslist op de server, en logt uit zodra een grens voorbij is."""

import time
from collections.abc import Callable

from django.contrib.auth import logout
from django.http import HttpRequest, HttpResponse

from accounts.models import Gebruiker

DAG = 24 * 3600


def grenzen(gebruiker: Gebruiker, blijven: bool) -> tuple[int, int]:
    """(seconden zonder activiteit, seconden in totaal)."""
    if gebruiker.rol == Gebruiker.Rol.LERAAR:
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
            else:
                sessie["actief"] = nu
        return get_response(request)

    return middleware
