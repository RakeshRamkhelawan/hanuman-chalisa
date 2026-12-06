"""Leest de kennisdocumenten uit `kennis/` en de referentiebestanden van de skill in de kennisbank
(FR-KEN-01/02/03/08/09, P18).

docker compose exec -T app python manage.py importeer_kennis

Herhaalbaar: alleen een nieuw of gewijzigd document wordt opnieuw ingelezen (`inhoud_hash`); een
verwijderd document verdwijnt. Alleen een goedgekeurd document krijgt blokken en gaat naar Mistral
Embed; een concept of ingetrokken document staat in de lijst zonder blokken, en komt dus nooit in
een antwoord. Een document met een onvolledige kop of een andere licentie wordt niet ingelezen en
gemeld; een eerdere versie ervan verdwijnt. Mislukt Mistral Embed, dan blijft alles zoals het was.
"""

from collections import Counter
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import httpx
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import transaction
from django.utils import timezone

from inhoud.skill import SKILL
from kennis.documenten import KENNIS, embed, knip, lees_document, schat_tokens
from kennis.models import Blok, Document, Koppeling
from kennis.skill import lees_skill

KOPPELINGEN = {"vers": "verzen", "persoon": "personen", "episode": "episodes", "thema": "themas"}
PER_AANROEP = (
    16  # blokken per aanroep van Mistral Embed: 16 × 600 tokens blijft ruim binnen de grens
)


def _kennis(map: Path) -> Iterator[tuple[str, dict | ValueError]]:  # noqa: A002
    for pad in sorted(map.rglob("*.md")):
        if pad.name != "README.md":
            try:
                yield pad.relative_to(map).as_posix(), lees_document(pad, map)
            except ValueError as fout:
                yield pad.relative_to(map).as_posix(), fout


class Command(BaseCommand):
    help = "Leest de kennisdocumenten uit kennis/ en de skill in de kennisbank."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--map", type=Path, default=KENNIS, help="De map met kennis.")
        parser.add_argument("--skill", type=Path, default=SKILL, help="De map met de skill.")

    def handle(self, *args: object, map: Path, skill: Path, **opties: object) -> None:  # noqa: A002
        # Een typefout in de map zou alle documenten "verwijderd" laten lijken, en ze wissen (#112).
        for naam, pad in (("--map", map), ("--skill", skill)):
            if not pad.is_dir():
                raise CommandError(
                    f"{naam} {pad} bestaat niet; de kennisbank blijft zoals hij was."
                )
        telling: Counter[str] = Counter()
        geldig = set()
        gewijzigd = []
        for relatief, doc in [*_kennis(map), *((d["pad"], d) for d in lees_skill(skill))]:
            if isinstance(doc, ValueError):
                self.stderr.write(f"Niet ingelezen: {relatief}: {doc}.")
                telling["niet ingelezen"] += 1
                continue
            geldig.add(relatief)
            if Document.objects.filter(pad=relatief, inhoud_hash=doc["inhoud_hash"]).exists():
                telling["ongewijzigd"] += 1
            else:
                gewijzigd.append(doc)
        try:
            telling.update(self._schrijf(gewijzigd))
        except (httpx.HTTPError, ValueError) as fout:
            self.stderr.write(
                f"Niet ingelezen: {len(gewijzigd)} documenten: Mistral Embed: {fout}."
            )
            telling["niet ingelezen"] += len(gewijzigd)
        _, weg = Document.objects.exclude(pad__in=geldig).delete()
        if weg.get("kennis.Document"):
            telling["verwijderd"] = weg["kennis.Document"]
        if telling:
            self.stdout.write(", ".join(f"{soort}: {n}" for soort, n in sorted(telling.items())))
        else:
            self.stdout.write(f"Geen kennisdocumenten in {map}.")

    def _schrijf(self, docs: list[dict]) -> Counter[str]:
        """Eerst alle vectoren, dan alles in één transactie; per document nieuw of bijgewerkt."""
        goedgekeurd = Document.Status.GOEDGEKEURD
        blokken = [knip(d["tekst"]) if d["kop"]["status"] == goedgekeurd else [] for d in docs]
        teksten = [tekst for stukken in blokken for tekst in stukken]
        vectoren = iter(
            [
                v
                for i in range(0, len(teksten), PER_AANROEP)
                for v in embed(teksten[i : i + PER_AANROEP])
            ]
        )
        telling: Counter[str] = Counter()
        with transaction.atomic():
            for doc, stukken in zip(docs, blokken, strict=True):
                nieuw = self._schrijf_document(doc, [(t, next(vectoren)) for t in stukken])
                telling["nieuw" if nieuw else "bijgewerkt"] += 1
        return telling

    def _schrijf_document(self, doc: dict, blokken: list[tuple[str, list[float]]]) -> bool:
        kop = doc["kop"]
        koppelingen = [(s, str(w)) for s, veld in KOPPELINGEN.items() for w in kop.get(veld) or []]
        document, nieuw = Document.objects.update_or_create(
            pad=doc["pad"],
            defaults={
                **{v: kop[v] for v in ["titel", "bron", "auteur_traditie", "soort"]},
                "licentie": kop["licentie"],
                "status": kop["status"],
                "goedgekeurd_door": kop["goedgekeurd_door"] or "",
                "goedgekeurd_op": kop["goedgekeurd_op"]
                if isinstance(kop["goedgekeurd_op"], date)
                else None,
                "inhoud_hash": doc["inhoud_hash"],
                "geimporteerd_op": timezone.now(),
            },
        )
        document.blokken.all().delete()
        for nummer, (tekst, vector) in enumerate(blokken, start=1):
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
