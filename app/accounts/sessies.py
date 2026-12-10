"""Ingelogde sessies bekijken en beëindigen (ASVS V7.4.3, V7.4.5, V7.5.2, #155).

Sessies staan in de database (`django.contrib.sessions`). De sessiesleutel is het cookie, dus die
komt nooit in een pagina: een sessie heet daar naar een korte hash van de sleutel.
"""

import hashlib
from datetime import UTC, datetime

from django.contrib.sessions.models import Session
from django.utils import timezone
from django.utils.translation import gettext as _

# Volgorde telt: Edge en Opera noemen zich ook Chrome, Chrome noemt zich ook Safari.
BROWSERS = [("Edg/", "Edge"), ("OPR/", "Opera"), ("Firefox/", "Firefox"), ("Chrome/", "Chrome"),
            ("Safari/", "Safari")]  # fmt: skip
SYSTEMEN = [("Android", "Android"), ("iPhone", "iPhone"), ("iPad", "iPad"),
            ("Windows", "Windows"), ("Mac OS X", "Mac"), ("Linux", "Linux")]  # fmt: skip
_NOOIT = datetime.fromtimestamp(0, UTC)


def apparaat(user_agent: str) -> str:
    """Een korte naam ("Firefox op Windows"); de volledige User-Agent bewaren we niet."""
    browser = next((naam for teken, naam in BROWSERS if teken in user_agent), _("Browser"))
    systeem = next((naam for teken, naam in SYSTEMEN if teken in user_agent), "")
    if not systeem:
        return browser
    return _("%(browser)s op %(systeem)s") % {"browser": browser, "systeem": systeem}


def kenmerk(sleutel: str) -> str:
    return hashlib.sha256(sleutel.encode()).hexdigest()[:16]


def lijst(gebruiker_id: int | None = None) -> list[tuple[Session, dict]]:
    """Lopende ingelogde sessies van één gebruiker, of (None) van iedereen."""
    # shortcut: leest elke sessie; prima bij honderden, een eigen tabel met gebruiker bij veel meer.
    uit = []
    for sessie in Session.objects.filter(expire_date__gt=timezone.now()):
        gegevens = sessie.get_decoded()
        wie = gegevens.get("_auth_user_id")
        if wie and (gebruiker_id is None or wie == str(gebruiker_id)):
            uit.append((sessie, gegevens))
    return uit


def overzicht(gebruiker_id: int, huidige: str | None) -> list[dict]:
    """Voor Mijn account: dit apparaat eerst, daarna het laatst actieve."""
    rijen = [
        {
            "kenmerk": kenmerk(sessie.pk),
            "apparaat": gegevens.get("apparaat") or _("Onbekend apparaat"),
            "ingelogd": _tijd(gegevens.get("ingelogd")),
            "actief": _tijd(gegevens.get("actief")),
            "dit": sessie.pk == huidige,
        }
        for sessie, gegevens in lijst(gebruiker_id)
    ]
    return sorted(rijen, key=lambda r: (not r["dit"], -(r["actief"] or _NOOIT).timestamp()))


def beeindig(gebruiker_id: int | None = None, behalve: str | None = None, alleen: str = "") -> int:
    """Sessies weg van één gebruiker of (None) van iedereen; `behalve` blijft staan, `alleen` is
    een kenmerk uit `overzicht`. Geeft het aantal."""
    weg = [
        sessie.pk
        for sessie, _gegevens in lijst(gebruiker_id)
        if sessie.pk != behalve and (not alleen or kenmerk(sessie.pk) == alleen)
    ]
    Session.objects.filter(pk__in=weg).delete()
    return len(weg)


def _tijd(waarde: float | None) -> datetime | None:
    return datetime.fromtimestamp(waarde, UTC) if waarde else None
