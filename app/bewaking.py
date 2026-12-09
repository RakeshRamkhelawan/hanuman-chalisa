"""Elk uur (P12, ADR 0032): fouten in het logboek en weinig schijfruimte naar Better Stack.

Draait als `docker compose run --rm bewaking`, gestart door de timer op de server. Alles in orde:
heartbeat op het adres zelf; anders op `<adres>/fail`, en Better Stack mailt Loes één keer per
storing. Blijft de heartbeat uit (script draait niet), dan mailt Better Stack ook.
De details staan in het logboek.
"""

import contextlib
import json
import os
import shutil
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from backup import meld

VENSTER = timedelta(minutes=65)  # de timer draait elk uur; een beetje overlap mist niets
MINIMAAL_VRIJ = 0.15  # P12


def fouten_sinds(map_: Path, sinds: datetime) -> int:
    """Regels van niveau ERROR of hoger, ook in het bestand van gisteren (delaycompress)."""
    aantal = 0
    for pad in (map_ / "app.jsonl.1", map_ / "app.jsonl"):
        if not pad.exists():
            continue
        with pad.open(encoding="utf-8", errors="replace") as bestand:
            for regel in bestand:
                with contextlib.suppress(ValueError, KeyError, TypeError):
                    gegevens = json.loads(regel)
                    if gegevens["niveau"] in ("ERROR", "CRITICAL") and (
                        datetime.fromisoformat(gegevens["tijd"]) >= sinds
                    ):
                        aantal += 1
    return aantal


def main() -> int:
    map_ = Path(os.environ.get("LOG_MAP", "/logs"))
    problemen = []
    fouten = fouten_sinds(map_, datetime.now(UTC) - VENSTER)
    if fouten:
        problemen.append(f"{fouten} fout(en) in het logboek van het afgelopen uur")
    # De timer op de server geeft de NTP-stand van de server mee (V16.2.2, #153).
    if os.environ.get("KLOK_GESYNCHRONISEERD") != "yes":
        problemen.append("de klok van de server is niet gesynchroniseerd (of onbekend)")
    schijf = shutil.disk_usage(map_)
    if schijf.free / schijf.total < MINIMAAL_VRIJ:
        problemen.append(f"nog {schijf.free / schijf.total:.0%} schijfruimte vrij")
    for probleem in problemen:
        print(f"Bewaking: {probleem}", file=sys.stderr)
    meld("/fail" if problemen else "", "BEWAKING_HEARTBEAT_URL")
    return 1 if problemen else 0


if __name__ == "__main__":
    sys.exit(main())
