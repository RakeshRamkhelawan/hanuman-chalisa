"""Afremmen bij foute inlogpogingen (SEC-AUT-03/11) en bij aanmelden (SEC-AUT-12).

Geteld per e-mailadres (ook als er geen account bij hoort, zodat de reactie niets verraadt,
SEC-AUT-07) en per IP-adres. Vanaf de eerste drempel wacht je steeds langer (2, 4, 8 … seconden),
vanaf de tweede is inloggen een tijd geblokkeerd. Een geslaagde inlog wist de telling van dat adres.
"""

import hashlib
import ipaddress
import time
from dataclasses import dataclass
from datetime import timedelta

from django.core.cache import cache
from django.utils import timezone

from accounts.models import Gebruiker
from kern.beveiliging import Soort, log
from meldingen.mail import zet_klaar


@dataclass(frozen=True)
class Regel:
    wachten_vanaf: int
    blokkeren_vanaf: int
    blokkade: timedelta


STUDENT = Regel(5, 10, timedelta(minutes=15))
LERAAR = Regel(3, 5, timedelta(hours=1))
IP = Regel(5, 10, timedelta(minutes=15))


def _adres(email: str) -> str:
    """Een hash: het e-mailadres zelf komt niet in de cachetabel (en dus niet in back-ups)."""
    return hashlib.sha256(email.encode()).hexdigest()


def _sleutels(email: str, ip: str) -> list[tuple[str, Regel]]:
    leraar = Gebruiker.objects.filter(email=email, rol__in=["leraar", "beheerder"]).exists()
    sleutels = [(f"inloggen:email:{_adres(email)}", LERAAR if leraar else STUDENT)]
    if _telt(ip):
        sleutels.append((f"inloggen:ip:{ip}", IP))
    return sleutels


def _telt(ip: str) -> bool:
    # Bezoekers via IPv6 komen nu binnen met één intern Docker-adres (docs/server.md, #17);
    # tellen per IP zou dan iedereen op IPv6 samen blokkeren. Daarom alleen echte adressen.
    try:
        return not ipaddress.ip_address(ip).is_private
    except ValueError:
        return False


def _wacht(telling: dict, regel: Regel) -> float:
    fouten, laatst = telling["fouten"], telling["laatst"]
    if fouten >= regel.blokkeren_vanaf:
        return laatst + regel.blokkade.total_seconds() - time.time()
    if fouten >= regel.wachten_vanaf:
        return laatst + 2 ** (fouten - regel.wachten_vanaf + 1) - time.time()
    return 0


def wachttijd(email: str, ip: str, bekend: bool = False) -> int:
    """Seconden tot de volgende poging mag; 0 als het nu mag. Een bekend apparaat van de leraar
    telt niet mee voor de blokkade per account: wie het adres kent, sluit de leraar zo niet
    buiten (alleen de blokkade per IP-adres geldt dan)."""
    sleutels = [(s, r) for s, r in _sleutels(email, ip) if not (bekend and ":email:" in s)]
    wachten = [_wacht(t, r) for s, r in sleutels if (t := cache.get(s))]
    return max([0, *[round(w + 0.5) for w in wachten]])


def fout(email: str, ip: str, soort: str = Soort.INLOGGEN_MISLUKT) -> None:
    """Telt een foute poging en zet die in het beveiligingslog, met het account als dat bestaat
    (het e-mailadres zelf nooit, SEC-LOG-02)."""
    persoon = Gebruiker.objects.filter(email=email).first()
    log(soort, persoon)
    # shortcut: tellen in de databasecache is niet atomair; bij
    # gelijktijdige pogingen kan er een wegvallen. De wachttijd vangt dat ruim op.
    for sleutel, regel in _sleutels(email, ip):
        telling = cache.get(sleutel) or {"fouten": 0}
        telling = {"fouten": telling["fouten"] + 1, "laatst": time.time()}
        cache.set(sleutel, telling, int(regel.blokkade.total_seconds()))
        if telling["fouten"] == regel.blokkeren_vanaf:
            log(Soort.GEBLOKKEERD, persoon, per="ip" if regel is IP else "account")
        if regel is LERAAR and telling["fouten"] == regel.blokkeren_vanaf:
            tot = timezone.localtime() + regel.blokkade
            zet_klaar(email, "leraar_geblokkeerd", tot=tot.strftime("%H:%M"))


def gelukt(email: str) -> None:
    cache.delete(f"inloggen:email:{_adres(email)}")


PER_UUR = 5  # aanmelden en opnieuw versturen (SEC-AUT-12)


def _per_uur(sleutel: str) -> bool:
    """Telt een poging; False vanaf de 6e binnen het uur."""
    nu = time.time()
    tijden = [t for t in cache.get(sleutel, []) if nu - t < 3600]
    if len(tijden) >= PER_UUR:
        return False
    cache.set(sleutel, [*tijden, nu], 3600)
    return True


def aanmelden(ip: str) -> bool:
    """Hooguit 5 aanmeldingen per IP-adres per uur (FR-ACC-12)."""
    return not _telt(ip) or _per_uur(f"aanmelden:ip:{ip}")


def per_adres(soort: str, email: str, ip: str) -> bool:
    """Hooguit 5 mails per uur, per adres en per IP-adres: een nieuwe bevestigingslink of een
    herstellink (SEC-AUT-12, en tegen mailbommen)."""
    return _per_uur(f"{soort}:email:{_adres(email)}") and (
        not _telt(ip) or _per_uur(f"{soort}:ip:{ip}")
    )
