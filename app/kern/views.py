from django.db import DatabaseError, connection
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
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
def voorbeeld(request: HttpRequest) -> HttpResponse:
    """Voorbeeldpagina van het ontwerpsysteem (E8, #11)."""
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
        return HttpResponse("fout", status=503, content_type="text/plain")
    return HttpResponse("ok", content_type="text/plain")
