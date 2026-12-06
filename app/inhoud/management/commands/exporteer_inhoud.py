"""Schrijft de leerinhoud uit de database terug naar `skill/` (FR-INH-03, P15).

docker compose exec -T app python manage.py exporteer_inhoud --map /tmp/skill

Alleen wat in de database anders is, verandert in de bestanden: na een export zonder aanpassingen
is er geen verschil. `importeer_inhoud` leest het resultaat weer in als dezelfde inhoud.
"""

from pathlib import Path

from django.core.management.base import BaseCommand, CommandParser

from inhoud.models import Oefenvraag, Vers, Woord
from inhoud.skill import (
    SKILL,
    schrijf_lagen,
    schrijf_oefenvragen,
    schrijf_verzen,
    schrijf_woorden,
)


def _kop(pad: Path, standaard: str) -> str:
    return pad.read_text(encoding="utf-8").split("\n", 1)[0] if pad.exists() else standaard


class Command(BaseCommand):
    help = "Schrijft verzen, lagen, woorden en oefenvragen uit de database terug naar skill/."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--map", type=Path, default=SKILL, help="De map van de skill.")

    def handle(self, *args: object, map: Path, **opties: object) -> None:  # noqa: A002
        bestanden: dict[Path, str | None] = {}  # None: bestand hoort er niet meer te zijn
        verzen = Vers.objects.filter(taal="nl").prefetch_related("lagen")
        tekst = map / "references" / "tekst.md"
        velden = ["devanagari", "transliteratie", "vertaling"]
        bestanden[tekst] = schrijf_verzen(
            tekst.read_text(encoding="utf-8"),
            {v.code: {veld: getattr(v, veld) for veld in velden} for v in verzen},
        )
        for station in sorted({v.station for v in verzen}):
            pad = map / "lagen" / f"station-{station}.md"
            bestanden[pad] = schrijf_lagen(
                _kop(pad, f"# Station {station}"),
                {
                    v.code: {
                        laag.soort: (laag.tekst, laag.bronnen)
                        for laag in sorted(v.lagen.all(), key=lambda laag: laag.id)
                        if laag.taal == "nl"
                    }
                    for v in verzen
                    if v.station == station
                },
            )
        lijst = map / "references" / "woordenlijst.md"
        bestanden[lijst] = schrijf_woorden(
            lijst.read_text(encoding="utf-8"),
            list(Woord.objects.filter(taal="nl").values("woord", "betekenis", "verzen")),
        )
        vragen = list(
            Oefenvraag.objects.filter(taal="nl").values(
                "station", "nummer", "vraag", "opties", "juist", "uitleg"
            )
        )
        for pad in (map / "oefenvragen").glob("station-*.md"):
            bestanden[pad] = None
        for station in sorted({v["station"] for v in vragen}):
            pad = map / "oefenvragen" / f"station-{station}.md"
            bestanden[pad] = schrijf_oefenvragen(
                _kop(pad, f"# Oefenvragen · Station {station}"),
                [v for v in vragen if v["station"] == station],
            )
        self._schrijf(map, bestanden)

    def _schrijf(self, map: Path, bestanden: dict[Path, str | None]) -> None:  # noqa: A002
        veranderd = []
        for pad, inhoud in sorted(bestanden.items()):
            oud = pad.read_text(encoding="utf-8") if pad.exists() else None
            if inhoud == oud:
                continue
            if inhoud is None:
                pad.unlink()
            else:
                pad.parent.mkdir(parents=True, exist_ok=True)
                pad.write_text(inhoud, encoding="utf-8", newline="\n")
            veranderd.append(pad.relative_to(map).as_posix())
        if veranderd:
            self.stdout.write("Bijgewerkt: " + ", ".join(veranderd) + ".")
        else:
            self.stdout.write("Geen verschil: de skill is gelijk aan de database.")
