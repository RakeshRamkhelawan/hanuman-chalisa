"""Logboek (E7 §9, SEC-LOG-02, NFR-PRV-02): één regel JSON per gebeurtenis, zonder persoonsgegevens.

Per verzoek komen er een verzoeknummer, het interne gebruikerskenmerk en een ingekort IP-adres bij.
Nooit in het logboek: links (alleen het routepatroon), foutteksten (daar kan invoer in staan)
en inhoud.
"""

import contextvars
import ipaddress
import json
import logging
import traceback
from datetime import UTC, datetime

from django.conf import settings
from django.http import HttpRequest

# Het lopende verzoek, voor regels die Django of de app zonder verzoek erbij schrijft.
VERZOEK: contextvars.ContextVar[HttpRequest | None] = contextvars.ContextVar(
    "verzoek", default=None
)


def klant_ip(request: HttpRequest) -> str:
    # Caddy zet de laatste waarde van X-Forwarded-For. Alleen van Caddy geloven we die: een andere
    # container zou anders een adres kunnen verzinnen en de tellers per IP omzeilen (#153, H1).
    afzender = request.META.get("REMOTE_ADDR", "")
    if afzender != settings.PROXY_ADRES:
        return afzender
    doorgestuurd = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[-1].strip()
    return doorgestuurd or afzender


def kort_ip(ip: str) -> str:
    """IPv4 tot /24, IPv6 tot /48: genoeg om een aanval te zien, niet om iemand aan te wijzen."""
    try:
        adres = ipaddress.ip_address(ip)
    except ValueError:
        return ""
    return str(ipaddress.ip_network(f"{adres}/{24 if adres.version == 4 else 48}", strict=False))


def gebeurtenis(record: logging.LogRecord) -> str:
    request = getattr(record, "request", None)
    if isinstance(request, HttpRequest):
        # Django zet hier het hele pad in ("Not Found: /…"); daar kan een sleutel of token in staan.
        route = request.resolver_match.route if request.resolver_match else "(onbekende route)"
        status = getattr(record, "status_code", "")
        return f"{status} {request.method} {route}".strip()
    return record.getMessage()


def gebruiker(request: HttpRequest) -> int | None:
    persoon = getattr(request, "user", None)  # er is pas een gebruiker met accounts (stap 4)
    return persoon.pk if persoon is not None and persoon.is_authenticated else None


class JsonOpmaak(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        regel: dict = {
            "tijd": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="seconds"),
            "niveau": record.levelname,
            "module": record.name,
            "gebeurtenis": gebeurtenis(record),
        }
        # "Not Found" schrijft Django pas na de middleware, met het verzoek erbij.
        request = getattr(record, "request", None) or VERZOEK.get()
        if isinstance(request, HttpRequest):
            regel.update(
                verzoek=getattr(request, "logboek_nummer", None),
                gebruiker=gebruiker(request),
                ip=kort_ip(klant_ip(request)),
            )
        if record.exc_info and record.exc_info[0]:
            soort, _fout, stapel = record.exc_info
            regel["fout"] = soort.__name__
            regel["stapel"] = "".join(traceback.format_tb(stapel))
        return json.dumps(regel, ensure_ascii=False)
