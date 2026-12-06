"""De oefenvragen in skill/oefenvragen/ (FR-OEF-01) en hoe de import ze inleest."""

import re
import shutil
from collections import Counter
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import CommandError, call_command

from inhoud.models import Oefenvraag
from inhoud.skill import SKILL, lees_oefenvragen

VRAAG = "## {n}\n\nWie?\n\n- [ ] a\n- [x] b\n- [ ] c\n\n**Uitleg:** omdat. (vers 1)\n\n"


def eigen_skill(tmp_path: Path, tekst: str) -> Path:
    """Een skill met alleen een station 1 aan oefenvragen."""
    map = tmp_path / "skill" / "oefenvragen"
    map.mkdir(parents=True)
    (map / "station-1.md").write_text(tekst, encoding="utf-8")
    return map.parent


def vragen(aantal: int) -> str:
    return "".join(VRAAG.format(n=n) for n in range(1, aantal + 1))


@pytest.mark.eis("FR-OEF-01")
def test_elk_station_heeft_genummerde_vragen_met_uitleg_en_vers():
    """Aantal, opties en het ene juiste antwoord bewaakt `lees_oefenvragen` zelf."""
    alle = lees_oefenvragen(SKILL)
    for station in {v["station"] for v in alle}:
        nummers = [v["nummer"] for v in alle if v["station"] == station]
        assert nummers == list(range(1, len(nummers) + 1)), station
    for v in alle:
        assert re.search(r"\(vers [^()]+\)$", v["uitleg"]), (v["station"], v["nummer"])


@pytest.mark.eis("FR-OEF-01")
def test_lezen_geeft_vraag_opties_juist_en_uitleg(tmp_path):
    eerste = lees_oefenvragen(eigen_skill(tmp_path, vragen(5)))[0]
    assert eerste == {
        "station": 1,
        "nummer": 1,
        "vraag": "Wie?",
        "opties": ["a", "b", "c"],
        "juist": 1,
        "uitleg": "omdat. (vers 1)",
    }


@pytest.mark.parametrize(
    "fout",
    ["- [x] c", "- [ ] c\n- [ ] d\n- [ ] e\n- [ ] f"],
    ids=["twee juiste antwoorden", "zes opties"],
)
def test_lezen_weigert_een_kapotte_vraag(tmp_path, fout):
    tekst = vragen(5).replace("- [ ] c", fout, 1)
    with pytest.raises(ValueError, match="station-1.md vraag 1"):
        lees_oefenvragen(eigen_skill(tmp_path, tekst))


def test_lezen_weigert_te_weinig_vragen(tmp_path):
    with pytest.raises(ValueError, match="5 tot 10 vragen"):
        lees_oefenvragen(eigen_skill(tmp_path, vragen(4)))


@pytest.mark.django_db
@pytest.mark.eis("FR-OEF-01", "FR-INH-01")
def test_import_zet_de_oefenvragen_in_de_database():
    call_command("importeer_inhoud", stdout=StringIO())
    per_station = Counter(Oefenvraag.objects.values_list("station", flat=True))
    assert per_station == {1: 8, 2: 6, 3: 6, 4: 6, 5: 10, 6: 10}  # brief van #34
    for vraag in Oefenvraag.objects.all():
        vraag.full_clean()
    eerste = Oefenvraag.objects.get(station=1, nummer=1)
    assert eerste.opties[eerste.juist] == "De spiegel van zijn geest"
    uit = StringIO()
    call_command("importeer_inhoud", stdout=uit)
    assert "nieuw" not in uit.getvalue() and "bijgewerkt" not in uit.getvalue()


@pytest.mark.django_db
def test_import_met_kapotte_vraag_schrijft_niets(tmp_path):
    kopie = shutil.copytree(SKILL, tmp_path / "skill")
    pad = kopie / "oefenvragen" / "station-1.md"
    pad.write_text(pad.read_text(encoding="utf-8").replace("- [ ]", "- [x]", 1), encoding="utf-8")
    with pytest.raises(CommandError, match="precies één"):
        call_command("importeer_inhoud", "--map", str(kopie), stdout=StringIO())
    assert not Oefenvraag.objects.exists()
