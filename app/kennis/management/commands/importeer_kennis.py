"""Leest de kennisdocumenten uit `kennis/` in de kennisbank (FR-KEN-01/02/03/08, P18).

docker compose exec -T app python manage.py importeer_kennis

Herhaalbaar: alleen een nieuw of gewijzigd document wordt opnieuw ingelezen (`inhoud_hash`); een
verwijderd document verdwijnt. Alleen een goedgekeurd document krijgt blokken en gaat naar Mistral
Embed; een concept of ingetrokken document staat in de lijst zonder blokken, en komt dus nooit in
een antwoord. Een document met een onvolledige kop of een andere licentie wordt niet ingelezen en
gemeld; een eerdere versie ervan verdwijnt.
"""

from collections import Counter
from datetime import date
from pathlib import Path

import httpx
from django.core.management.base import BaseCommand, CommandParser
from django.db import transaction
from django.utils import timezone

from kennis.documenten import KENNIS, embed, knip, lees_document, schat_tokens
from kennis.models import Blok, Document, Koppeling

KOPPELINGEN = {"vers": "verzen", "persoon": "personen", "episode": "episodes", "thema": "themas"}
PER_AANROEP = (
    16  # blokken per aanroep van Mistral Embed: 16 × 600 tokens blijft ruim binnen de grens
)


class Command(BaseCommand):
    help = "Leest de kennisdocumenten uit kennis/ in de kennisbank."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--map", type=Path, default=KENNIS, help="De map met kennis.")

    def handle(self, *args: object, map: Path, **opties: object) -> None:  # noqa: A002
        telling: Counter[str] = Counter()
        geldig = set()
        for pad in sorted(map.rglob("*.md")):
            if pad.name == "README.md":
                continue
            relatief = pad.relative_to(map).as_posix()
            try:
                doc = lees_document(pad, map)
            except ValueError as fout:
                self.stderr.write(f"Niet ingelezen: {relatief}: {fout}.")
                telling["niet ingelezen"] += 1
                continue
            geldig.add(relatief)
            if Document.objects.filter(pad=relatief, inhoud_hash=doc["inhoud_hash"]).exists():
                telling["ongewijzigd"] += 1
                continue
            try:
                telling["nieuw" if self._schrijf(doc) else "bijgewerkt"] += 1
            except (httpx.HTTPError, ValueError) as fout:
                self.stderr.write(f"Niet ingelezen: {relatief}: Mistral Embed: {fout}.")
                telling["niet ingelezen"] += 1
        _, weg = Document.objects.exclude(pad__in=geldig).delete()
        if weg.get("kennis.Document"):
            telling["verwijderd"] = weg["kennis.Document"]
        if telling:
            self.stdout.write(", ".join(f"{soort}: {n}" for soort, n in sorted(telling.items())))
        else:
            self.stdout.write(f"Geen kennisdocumenten in {map}.")

    def _schrijf(self, doc: dict) -> bool:
        """Schrijft één document met zijn blokken; True als het nieuw is."""
        kop = doc["kop"]
        blokken = knip(doc["tekst"]) if kop["status"] == Document.Status.GOEDGEKEURD else []
        vectoren = [
            v
            for i in range(0, len(blokken), PER_AANROEP)
            for v in embed(blokken[i : i + PER_AANROEP])
        ]
        koppelingen = [(s, str(w)) for s, veld in KOPPELINGEN.items() for w in kop.get(veld) or []]
        with transaction.atomic():
            document, nieuw = Document.objects.update_or_create(
                pad=doc["pad"],
                defaults={
                    **{v: kop[v] for v in ["titel", "bron", "auteur_traditie", "soort"]},
                    "licentie": kop["licentie"],
                    "status": kop["status"],
                    "goedgekeurd_door": kop["goedgekeurd_door"] or "",
                    "goedgekeurd_op": d if isinstance(d := kop["goedgekeurd_op"], date) else None,
                    "inhoud_hash": doc["inhoud_hash"],
                    "geimporteerd_op": timezone.now(),
                },
            )
            document.blokken.all().delete()
            for nummer, (tekst, vector) in enumerate(zip(blokken, vectoren, strict=True), start=1):
                blok = Blok.objects.create(
                    document=document,
                    volgnummer=nummer,
                    tekst=tekst,
                    tokens=schat_tokens(tekst),
                    embedding=vector,
                )
                Koppeling.objects.bulk_create(
                    Koppeling(blok=blok, soort=s, waarde=w) for s, w in koppelingen
                )
        return nieuw
