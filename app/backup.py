"""Dagelijkse back-up (P11, ADR 0031): dump → age → OVH-opslag (alleen toevoegen) + 7 dagen lokaal.

Draait als `docker compose run --rm backup`, gestart door de timer op de server. Meldt zich bij
Better Stack (heartbeat): bij succes op het adres zelf, bij een fout op `<adres>/fail`.
"""

import base64
import contextlib
import hashlib
import os
import subprocess  # noqa: S404 (vaste opdrachten zonder shell)
import sys
import tempfile
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

LOKAAL_BEWAREN = 7 * 24 * 3600  # seconden


def omgeving(naam: str) -> str:
    return os.environ[naam]


def maak_dump(map_: Path, nu: datetime) -> Path:
    """pg_dump (verbinding uit PGHOST e.d.) rechtstreeks door age; nooit onversleuteld op schijf."""
    pad = map_ / f"{omgeving('OMGEVING')}-{nu:%Y%m%dT%H%M%SZ}.dump.age"
    deel = map_ / f"{pad.name}.deel"
    with deel.open("wb") as uit:
        dump = subprocess.Popen(["/usr/bin/pg_dump", "--format=custom"], stdout=subprocess.PIPE)  # noqa: S603
        versleuteld = subprocess.run(  # noqa: S603
            ["/usr/bin/age", "--recipient", omgeving("BACKUP_AGE_ONTVANGER")],
            stdin=dump.stdout,
            stdout=uit,
            check=False,
        )
        if dump.stdout:
            dump.stdout.close()
        mislukt = dump.wait() or versleuteld.returncode
    if mislukt:
        deel.unlink()  # een half bestand zou blijven staan: ruim_op kijkt alleen naar *.dump.age
        raise RuntimeError("pg_dump of age mislukt")
    deel.rename(pad)
    return pad


def upload(pad: Path) -> None:
    """PUT naar de bucket; Object Lock vraagt Content-MD5. De sleutel gaat via stdin."""
    # shortcut: leest de dump in één keer voor de MD5; prima tot honderden MB, daarna in blokken.
    md5 = hashlib.md5(pad.read_bytes(), usedforsecurity=False).digest()
    gebruiker = f"{omgeving('BACKUP_S3_SLEUTEL')}:{omgeving('BACKUP_S3_GEHEIM')}"
    subprocess.run(  # noqa: S603
        [
            "/usr/bin/curl",
            "--fail-with-body",
            "--silent",
            "--show-error",
            "--max-time",
            "600",
            "--config",
            "-",
            "--aws-sigv4",
            f"aws:amz:{omgeving('BACKUP_S3_REGIO')}:s3",
            "--header",
            f"Content-MD5: {base64.b64encode(md5).decode()}",
            "--upload-file",
            str(pad),
            f"{omgeving('BACKUP_S3_URL')}/{pad.name}",
        ],
        input=f'user = "{gebruiker}"\n'.encode(),
        check=True,
    )


def kopieer_log(logmap: Path, werkmap: Path) -> Path | None:
    """Het logboek van gisteren (app.jsonl.1, na de rotatie van vannacht) versleuteld naar de
    opslag, waar Object Lock het onwijzigbaar houdt (ASVS V16.4.2/V16.4.3, #155). Wie de server
    overneemt, kan de lokale logs wijzigen, deze kopie niet. Geen bestand: gisteren niets gelogd."""
    # shortcut: valt de back-up een hele dag uit, dan krijgt die dag geen kopie (hij is dan .2.gz).
    bron = logmap / "app.jsonl.1"
    if not bron.exists():
        return None
    dag = datetime.fromtimestamp(bron.stat().st_mtime, UTC)
    pad = werkmap / f"{omgeving('OMGEVING')}-log-{dag:%Y%m%d}.jsonl.age"
    ontvanger = omgeving("BACKUP_AGE_ONTVANGER")
    subprocess.run(  # noqa: S603
        ["/usr/bin/age", "--recipient", ontvanger, "--output", str(pad), str(bron)], check=True
    )
    try:
        upload(pad)
    finally:
        pad.unlink(missing_ok=True)
    return pad


def ruim_op(map_: Path, nu: float) -> list[Path]:
    """Lokale kopieën ouder dan 7 dagen weg; alleen van deze omgeving, met het vaste patroon."""
    weg = [
        pad
        for pad in map_.glob(f"{omgeving('OMGEVING')}-*.dump.age")
        if nu - pad.stat().st_mtime > LOKAAL_BEWAREN
    ]
    for pad in weg:
        pad.unlink()
    return weg


def meld(achtervoegsel: str = "", naam: str = "BACKUP_HEARTBEAT_URL") -> None:
    """Heartbeat bij Better Stack; ook gebruikt door bewaking.py."""
    adres = omgeving(naam) + achtervoegsel
    if not adres.startswith("https://"):
        raise ValueError(f"{naam} moet met https:// beginnen")
    # Alleen https, hierboven gecontroleerd.
    urllib.request.urlopen(adres, timeout=10).close()  # noqa: S310  # nosec B310


def leg_vast(gelukt: bool, grootte: int = 0) -> None:
    """Eén regel in `kern_backupronde` voor het dashboard (#171). Waarden komen uit deze code,
    niet van buiten; psql leest ze als variabelen. Een fout hier laat de back-up zelf heel."""
    sql = (
        "INSERT INTO kern_backupronde (aangemaakt, gewijzigd, gelukt, grootte) "
        "VALUES (now(), now(), :gelukt, :grootte);"
    )
    opdracht = ["/usr/bin/psql", "--no-psqlrc", "--quiet", "-v", "ON_ERROR_STOP=1"]
    opdracht += ["-v", f"gelukt={'true' if gelukt else 'false'}", "-v", f"grootte={int(grootte)}"]
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        subprocess.run(  # noqa: S603
            opdracht, input=sql.encode(), check=True, timeout=30, capture_output=True
        )


def main() -> int:
    map_ = Path(os.environ.get("BACKUP_MAP", "/backups"))
    minimum = int(os.environ.get("BACKUP_MINIMUM_BYTES", "1000"))
    try:
        pad = maak_dump(map_, datetime.now(UTC))
        grootte = pad.stat().st_size
        if grootte < minimum:
            raise RuntimeError(f"verdacht klein: {grootte} bytes (minimum {minimum})")
        upload(pad)
        ruim_op(map_, time.time())  # pas na een geslaagde upload
        logkopie = kopieer_log(
            Path(os.environ.get("LOG_MAP", "/logs")), Path(tempfile.gettempdir())
        )
    except Exception as fout:
        print(f"Back-up mislukt: {fout}", file=sys.stderr)
        leg_vast(gelukt=False)
        with contextlib.suppress(OSError, ValueError, KeyError):
            meld("/fail")
        return 1
    leg_vast(gelukt=True, grootte=grootte)
    meld()
    print(f"Back-up gelukt: {pad.name} ({grootte} bytes)")
    print(f"Logkopie: {logkopie.name if logkopie else 'geen (gisteren niets gelogd)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
