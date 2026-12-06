"""Leest verzen, lagen, woorden en oefenvragen uit `skill/` in de database (FR-INH-01, ADR 0009).

docker compose exec -T app python manage.py importeer_inhoud

Herhaalbaar: wat niet veranderd is, blijft staan. Heeft Loes een tekst aangepast en is de skill
ook veranderd, dan slaat de import die tekst over en meldt hem; `--overschrijf` vervangt hem toch.
"""

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import transaction

from inhoud.models import Laag, Oefenvraag, UitDeSkill, Vers, Woord
from inhoud.skill import SKILL, lees_oefenvragen, lees_verzen, lees_woorden


def _hash(waarden: dict[str, Any]) -> str:
    return hashlib.sha256(
        json.dumps(waarden, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


class Command(BaseCommand):
    help = "Leest verzen, lagen, woorden en oefenvragen uit skill/ in de database."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--map", type=Path, default=SKILL, help="De map van de skill.")
        parser.add_argument(
            "--overschrijf",
            action="store_true",
            help="Vervang ook teksten die Loes heeft aangepast.",
        )

    def handle(self, *args: object, map: Path, overschrijf: bool, **opties: object) -> None:  # noqa: A002
        try:
            verzen, woorden, vragen = lees_verzen(map), lees_woorden(map), lees_oefenvragen(map)
        except (ValueError, OSError) as fout:
            raise CommandError(f"De skill in {map} kan niet worden ingelezen: {fout}") from fout
        self.telling: Counter[str] = Counter()
        self.overgeslagen: list[str] = []
        self.overschrijf = overschrijf
        with transaction.atomic():
            for v in verzen:
                lagen = v.pop("lagen")
                vers = self._schrijf(Vers, {"code": v.pop("code")}, v)
                for soort, (tekst, bronnen) in lagen.items():
                    sleutel = {"vers": vers, "soort": soort, "taal": "nl"}
                    self._schrijf(Laag, sleutel, {"tekst": tekst, "bronnen": bronnen})
            for w in woorden:
                self._schrijf(Woord, {"woord": w.pop("woord")}, w)
            for q in vragen:
                sleutel = {"station": q.pop("station"), "nummer": q.pop("nummer"), "taal": "nl"}
                self._schrijf(Oefenvraag, sleutel, q)
        self.stdout.write(", ".join(f"{soort}: {n}" for soort, n in sorted(self.telling.items())))
        if self.overgeslagen:
            self.stdout.write(
                "Niet overschreven, want aangepast in de database: "
                + ", ".join(self.overgeslagen)
                + ". Vervang ze toch met --overschrijf."
            )

    def _schrijf(self, model: type[UitDeSkill], sleutel: dict, waarden: dict) -> Any:
        nieuw = _hash(waarden)
        obj = model.objects.filter(**sleutel).first()  # type: ignore[attr-defined]
        if obj is None:
            self.telling["nieuw"] += 1
            return model.objects.create(**sleutel, **waarden, bron_hash=nieuw)  # type: ignore[attr-defined]
        if obj.bron_hash == nieuw:
            self.telling["ongewijzigd"] += 1
            return obj
        huidig = _hash({veld: getattr(obj, veld) for veld in waarden})
        if huidig not in (obj.bron_hash, nieuw) and not self.overschrijf:
            self.telling["overgeslagen"] += 1
            self.overgeslagen.append(f"{model._meta.verbose_name} {obj}")
            return obj
        for veld, waarde in waarden.items():
            setattr(obj, veld, waarde)
        obj.bron_hash = nieuw
        obj.save()
        self.telling["bijgewerkt"] += 1
        return obj
