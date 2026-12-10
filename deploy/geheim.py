#!/usr/bin/env python3
"""Eén geheim in .env van productie zetten, door Loes (P08, #56).

Gebruik op de server: sudo hanuman-geheim NAAM. Het script vraagt de waarde onzichtbaar en
vergelijkt alleen de vorm met de werkende waarde van test: zelfde lengte, dezelfde leestekens op
dezelfde plek, en hetzelfde vaste begin tot het eerste leesteken (zoals `https` of het voorvoegsel
van een sleutel). Het toont nooit tekens van een geheim, alleen ja of nee. Een bestaande regel met
dezelfde naam wordt vervangen, er komt geen tweede bij.
Geïnstalleerd als /usr/local/sbin/hanuman-geheim (root, 755)."""

import getpass
import os
import pwd
import re
import sys
import tempfile
from pathlib import Path

NAMEN = {
    "EMAIL_HOST_PASSWORD",
    "MISTRAL_API_KEY",
    "BACKUP_S3_SLEUTEL",
    "BACKUP_S3_GEHEIM",
    "BACKUP_HEARTBEAT_URL",
    "BEWAKING_HEARTBEAT_URL",
}
TEST = Path("/srv/hanumanchalisa/test/.env")
PROD = Path("/srv/hanumanchalisa/prod/.env")


def lees(pad: Path) -> list[str]:
    with pad.open(encoding="utf-8") as f:
        return f.read().splitlines()


def waarde(regels: list[str], naam: str) -> str:
    for regel in regels:
        if regel.startswith(f"{naam}="):
            return regel.split("=", 1)[1]
    return ""


def skelet(tekst: str) -> list[tuple[int, str]]:
    return [(i, t) for i, t in enumerate(tekst) if not t.isalnum()]


def begin(tekst: str) -> str:
    gevonden = re.search(r"[^A-Za-z0-9]", tekst)
    return tekst[: gevonden.start()] if gevonden else ""


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in NAMEN:
        print("Gebruik: sudo hanuman-geheim " + " | ".join(sorted(NAMEN)))
        return 2
    naam = sys.argv[1]
    nieuw = getpass.getpass(f"{naam} plakken (onzichtbaar), dan Enter: ").strip()
    voorbeeld = waarde(lees(TEST), naam)
    vorm = (
        bool(nieuw)
        and len(nieuw) == len(voorbeeld)
        and skelet(nieuw) == skelet(voorbeeld)
        and begin(nieuw) == begin(voorbeeld)
    )
    anders = nieuw != voorbeeld
    print(f"vorm gelijk aan die van test: {'ja' if vorm else 'nee'}")
    print(f"anders dan op test: {'ja' if anders else 'nee'}")
    if not (vorm and anders):
        print("niet opgeslagen")
        return 1
    regels = [r for r in lees(PROD) if not r.startswith(f"{naam}=")] + [f"{naam}={nieuw}"]
    hanuman = pwd.getpwnam("hanuman")
    fd, tijdelijk = tempfile.mkstemp(dir=PROD.parent)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write("\n".join(regels) + "\n")
    Path(tijdelijk).chmod(0o600)
    os.chown(tijdelijk, hanuman.pw_uid, hanuman.pw_gid)
    Path(tijdelijk).replace(PROD)
    print("opgeslagen: ja")
    return 0


if __name__ == "__main__":
    sys.exit(main())
