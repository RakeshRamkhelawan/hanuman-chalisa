"""Mail aan de leraar bij inloggen vanaf een nieuw apparaat of een nieuwe browser (FR-ACC-11,
SEC-AUT-10). Aan het signaal user_logged_in, zodat elke inlogroute meedoet (ook met een codestap).

Het kenmerk is een willekeurige cookie; de database kent alleen de hash (BekendApparaat). De
cookie zelf zet accounts.middleware.apparaatcookie op het antwoord.
"""

import secrets

from django.conf import settings
from django.http import HttpRequest
from django.urls import reverse
from django.utils import formats, timezone
from django.utils.translation import gettext as _

from accounts.models import BekendApparaat, Gebruiker
from meldingen.mail import zet_klaar


def cookienaam() -> str:
    """Via https alleen voor precies deze host (ASVS V3.3.1/V3.3.3, #152); `__Host-` vraagt
    Secure, dus lokaal over http zonder voorvoegsel."""
    return "__Host-apparaat" if settings.SESSION_COOKIE_SECURE else "apparaat"


BEWAREN = 5 * 365 * 24 * 3600  # langlevend: een gewiste cookie geeft hooguit een mail te veel

# Volgorde telt: Edge en Opera noemen ook Chrome, Chrome noemt ook Safari.
BROWSERS = [("Edg/", "Edge"), ("OPR/", "Opera"), ("Firefox/", "Firefox"), ("Chrome/", "Chrome")]
SYSTEMEN = [
    ("iPhone", "iPhone"),
    ("iPad", "iPad"),
    ("Android", "Android"),
    ("Windows", "Windows"),
    ("Macintosh", "Mac"),
    ("Linux", "Linux"),
]


def soort(user_agent: str) -> str:
    """'Firefox op Windows': alleen browser en systeem, geen versie en geen locatie."""
    browser = next((naam for teken, naam in BROWSERS if teken in user_agent), None)
    if browser is None and "Safari/" in user_agent:
        browser = "Safari"
    systeem = next((naam for teken, naam in SYSTEMEN if teken in user_agent), None)
    browser = browser or _("onbekende browser")
    if systeem is None:
        return browser
    return _("%(browser)s op %(systeem)s") % {"browser": browser, "systeem": systeem}


def bij_inloggen(
    sender: object, request: HttpRequest | None, user: Gebruiker, **kwargs: object
) -> None:
    # Zonder echt verzoek (force_login) is er geen browser om te herkennen; een echt verzoek
    # heeft altijd SERVER_NAME (WSGI), dat van force_login niet.
    if not user.is_leraar or request is None or "SERVER_NAME" not in request.META:
        return
    kenmerk = request.COOKIES.get(cookienaam()) or secrets.token_urlsafe(32)
    request.apparaat_kenmerk = kenmerk  # type: ignore[attr-defined]
    if BekendApparaat.nieuw(user, kenmerk):
        zet_klaar(
            user.email,
            "nieuw_apparaat",
            tijd=formats.date_format(timezone.localtime(), "j F Y, H:i"),
            apparaat=soort(request.headers.get("User-Agent", "")),
            link=request.build_absolute_uri(reverse("wachtwoord_vergeten")),
        )
