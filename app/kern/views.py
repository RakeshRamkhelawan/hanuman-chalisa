from django.conf import settings
from django.db import DatabaseError, connection
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from kern.rechten import openbaar

# Chaupai 1 uit skill/references/tekst.md; de echte verzen komen in stap 5 uit de database.
VOORBEELDVERS = {
    "devanagari": "जय हनुमान ज्ञान गुन सागर। जय कपीस तिहुँ लोक उजागर॥",
    "transliteratie": "jaya hanumāna jñāna guna sāgara | jaya kapīsa tihũ loka ujāgara ||",
    "vertaling": _(
        "Heil Hanuman, oceaan van wijsheid en deugd! Heil, heer der apen, "
        "die de drie werelden verlicht."
    ),
}

ICONEN = [
    ("pad", _("Pad")),
    ("reflectie", _("Reflectie")),
    ("reciteren", _("Reciteren")),
    ("account", _("Account")),
    ("gids", _("Gids")),
    ("slot", _("Privé")),
    ("vinkje", _("Gelezen")),
    ("info", _("Info")),
    ("waarschuwing", _("Let op")),
    ("pijl-terug", _("Terug")),
    ("pijl-verder", _("Verder")),
    ("versturen", _("Versturen")),
    ("lotus", _("Lotus")),
]


@openbaar
@require_GET
def welkom(request: HttpRequest) -> HttpResponse:
    """Welkomscherm (FR-OPN-01); wie al ingelogd is, gaat door naar Mijn pad."""
    if request.user.is_authenticated:
        return redirect("pad")
    return render(request, "kern/welkom.html", {"vers": VOORBEELDVERS})


def _verklaring(request: HttpRequest, sjabloon: str) -> HttpResponse:
    """FR-OPN-02 (#52): de melding "Concept" staat erboven tot Loes de teksten goedkeurt en
    PRIVACY_VERSIE een datum krijgt. Haar volledige naam komt uit `.env`, niet uit de repository."""
    context = {
        "contact": settings.CONTACT_EMAIL,
        "concept": settings.PRIVACY_VERSIE == "concept",
        "versie": settings.PRIVACY_VERSIE,
        "verantwoordelijke": settings.VERANTWOORDELIJKE,
    }
    return render(request, sjabloon, context)


@openbaar
@require_GET
def privacy(request: HttpRequest) -> HttpResponse:
    """Privacyverklaring (FR-OPN-02, P14)."""
    return _verklaring(request, "kern/privacy.html")


@openbaar
@require_GET
def voorwaarden(request: HttpRequest) -> HttpResponse:
    """Voorwaarden, met de regels voor de gids (FR-OPN-02, FR-OPN-05)."""
    return _verklaring(request, "kern/voorwaarden.html")


@openbaar
@require_GET
def toegankelijkheid(request: HttpRequest) -> HttpResponse:
    """Toegankelijkheidsverklaring (FR-OPN-02, P17)."""
    return _verklaring(request, "kern/toegankelijkheid.html")


@openbaar
@require_GET
def voorbeeld(request: HttpRequest) -> HttpResponse:
    """Voorbeeldpagina van het ontwerpsysteem (E8, #11); niet op productie (ASVS V13.4.5, #152)."""
    if not settings.VOORBEELD:
        raise Http404
    return render(request, "kern/voorbeeld.html", {"vers": VOORBEELDVERS, "iconen": ICONEN})


@openbaar
@never_cache
@require_GET
def gezond(request: HttpRequest) -> HttpResponse:
    """Gezondheidscheck voor de bewaking (FR-OPN-04): app draait en database is bereikbaar."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        return HttpResponse("fout", status=503, content_type="text/plain; charset=utf-8")
    return HttpResponse("ok", content_type="text/plain; charset=utf-8")
