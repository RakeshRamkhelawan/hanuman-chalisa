"""Afremmen en blokkeren bij foute inlogpogingen (SEC-AUT-03, SEC-AUT-11).

Geteld per e-mailadres (ook als er geen account bij hoort, zodat de reactie niets verraadt,
SEC-AUT-07) en per IP-adres. Vanaf de eerste drempel wacht je steeds langer (2, 4, 8 … seconden),
vanaf de tweede is inloggen een tijd geblokkeerd. Een geslaagde inlog wist de telling van dat adres.
"""

import ipaddress
import time
from dataclasses import dataclass
from datetime import timedelta

from django.core.cache import cache
from django.utils import timezone

from accounts.models import Gebruiker
from meldingen.mail import zet_klaar


@dataclass(frozen=True)
class Regel:
    wachten_vanaf: int
    blokkeren_vanaf: int
    blokkade: timedelta


STUDENT = Regel(5, 10, timedelta(minutes=15))
LERAAR = Regel(3, 5, timedelta(hours=1))
IP = Regel(5, 10, timedelta(minutes=15))


def _sleutels(email: str, ip: str) -> list[tuple[str, Regel]]:
    leraar = Gebruiker.objects.filter(email=email, rol=Gebruiker.Rol.LERAAR).exists()
    sleutels = [(f"inloggen:email:{email}", LERAAR if leraar else STUDENT)]
    try:
        # Bezoekers via IPv6 komen nu binnen met één intern Docker-adres (docs/server.md, #17);
        # tellen per IP zou dan iedereen op IPv6 samen blokkeren. Daarom alleen echte adressen.
        if not ipaddress.ip_address(ip).is_private:
            sleutels.append((f"inloggen:ip:{ip}", IP))
    except ValueError:
        pass
    return sleutels


def _wacht(telling: dict, regel: Regel) -> float:
    fouten, laatst = telling["fouten"], telling["laatst"]
    if fouten >= regel.blokkeren_vanaf:
        return laatst + regel.blokkade.total_seconds() - time.time()
    if fouten >= regel.wachten_vanaf:
        return laatst + 2 ** (fouten - regel.wachten_vanaf + 1) - time.time()
    return 0


def wachttijd(email: str, ip: str) -> int:
    """Seconden tot de volgende poging mag; 0 als het nu mag."""
    wachten = [_wacht(t, r) for s, r in _sleutels(email, ip) if (t := cache.get(s))]
    return max([0, *[round(w + 0.5) for w in wachten]])


def fout(email: str, ip: str) -> None:
    # shortcut: tellen in de databasecache is niet atomair (zoals de snelheidslimiet); bij
    # gelijktijdige pogingen kan er een wegvallen. De wachttijd vangt dat ruim op.
    for sleutel, regel in _sleutels(email, ip):
        telling = cache.get(sleutel) or {"fouten": 0}
        telling = {"fouten": telling["fouten"] + 1, "laatst": time.time()}
        cache.set(sleutel, telling, int(regel.blokkade.total_seconds()))
        if regel is LERAAR and telling["fouten"] == regel.blokkeren_vanaf:
            tot = timezone.localtime() + regel.blokkade
            zet_klaar(email, "leraar_geblokkeerd", tot=tot.strftime("%H:%M"))


def gelukt(email: str) -> None:
    cache.delete(f"inloggen:email:{email}")
