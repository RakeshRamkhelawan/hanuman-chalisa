"""Beveiligingslog (SEC-LOG-01/02): één regel per gebeurtenis in `kern.Beveiligingslog`.

    from kern.beveiliging import Soort, log
    log(Soort.EMAIL_GEWIJZIGD)                    # de ingelogde gebruiker van dit verzoek
    log(Soort.ROL_GEWIJZIGD, gebruiker, rol="leraar")

Het verzoek komt uit `kern.logboek.VERZOEK`; daaruit komen het ingekorte IP-adres, de gebruiker
(als die niet is meegegeven) en de naam van de view. Geef in `extra` nooit een wachtwoord, link,
sleutel, e-mailadres of inhoud mee.
"""

from typing import Any

from kern.logboek import VERZOEK, klant_ip, kort_ip
from kern.logboek import gebruiker as ingelogd
from kern.models import Beveiligingslog

Soort = Beveiligingslog.Soort


def log(soort: str, gebruiker: Any = None, **extra: Any) -> None:
    request = VERZOEK.get()
    if request is not None and request.resolver_match:
        # De naam van de view, niet het pad: daarin kan een token of BEHEER_PAD staan.
        extra.setdefault("waar", request.resolver_match.view_name)
    Beveiligingslog.objects.create(
        gebeurtenis=soort,
        gebruiker_id=gebruiker.pk if gebruiker else ingelogd(request) if request else None,
        ip=kort_ip(klant_ip(request)) if request else "",
        extra=extra,
    )
