"""Het exportcommando (FR-INH-03) en de inrichting van het beheerscherm (FR-INH-02)."""

import shutil
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import call_command

from inhoud.admin import OefenvraagFormulier
from inhoud.models import Laag, Oefenvraag, Vers, Woord
from inhoud.skill import SKILL, _lees_woordregel, _woordregel, lees_woorden
from kern.beheer import beheer

pytestmark = pytest.mark.django_db


def opdracht(naam: str, *args: str) -> str:
    uit = StringIO()
    call_command(naam, *args, stdout=uit)
    return uit.getvalue()


def lees(pad: Path) -> str:
    return pad.read_text(encoding="utf-8")


@pytest.fixture
def kopie(tmp_path: Path) -> Path:
    """Een kopie van de skill, ingelezen in de database."""
    map = shutil.copytree(SKILL, tmp_path / "skill")
    opdracht("importeer_inhoud", "--map", str(map))
    return map


def inhoud() -> dict[str, list]:
    velden = {
        Vers: ["code", "devanagari", "transliteratie", "vertaling"],
        Laag: ["vers__code", "soort", "tekst", "bronnen"],
        Woord: ["woord", "betekenis", "verzen"],
        Oefenvraag: ["station", "nummer", "vraag", "opties", "juist", "uitleg"],
    }
    return {m.__name__: sorted(m.objects.values_list(*v)) for m, v in velden.items()}


@pytest.mark.eis("FR-INH-03")
def test_export_zonder_aanpassingen_verandert_geen_enkel_bestand(kopie):
    assert "Geen verschil" in opdracht("exporteer_inhoud", "--map", str(kopie))
    for pad in SKILL.rglob("*.md"):
        assert lees(kopie / pad.relative_to(SKILL)) == lees(pad), pad


@pytest.mark.eis("FR-INH-03", "FR-INH-01")
def test_export_schrijft_aanpassingen_terug_en_import_leest_ze_gelijk_in(kopie):
    Vers.objects.filter(code="1").update(vertaling="Een nieuwe vertaling.")
    Laag.objects.filter(vers__code="22", soort="verhaal").update(tekst="Nieuw.", bronnen="")
    Woord.objects.filter(woord="Kapīsa").update(betekenis="*kapīśa* — heer van de apen")
    Woord.objects.filter(woord="Chalisa").delete()
    Woord.objects.create(woord="Bhakti", betekenis="toewijding", verzen=["33"])
    Oefenvraag.objects.filter(station=2, nummer=1).update(opties=["a", "b", "c"], juist=0)
    Oefenvraag.objects.create(station=2, nummer=7, vraag="Nieuw?", opties=["a", "b", "c"], juist=2)
    Oefenvraag.objects.filter(station=6).delete()
    verwacht = inhoud()

    uit = opdracht("exporteer_inhoud", "--map", str(kopie))
    assert "lagen/station-5.md" in uit and "oefenvragen/station-6.md" in uit
    assert lees(kopie / "lagen" / "station-1.md") == lees(SKILL / "lagen" / "station-1.md")
    assert not (kopie / "oefenvragen" / "station-6.md").exists()

    Vers.objects.all().delete()
    Woord.objects.all().delete()
    Oefenvraag.objects.all().delete()
    opdracht("importeer_inhoud", "--map", str(kopie))
    assert inhoud() == verwacht


def test_een_herschreven_woordregel_leest_terug_als_hetzelfde_woord():
    for woord in lees_woorden(SKILL):
        assert _lees_woordregel(_woordregel(woord)) == woord


@pytest.mark.eis("FR-INH-02")
def test_beheerinrichting_doorstaat_de_controles_van_django():
    for model in (Vers, Woord, Oefenvraag):
        assert beheer._registry[model].check() == [], model
    assert not beheer._registry[Vers].has_add_permission(None)
    assert not beheer._registry[Vers].has_delete_permission(None)


@pytest.mark.eis("FR-INH-02")
def test_oefenvraag_bewerken_met_een_optie_per_regel_en_nummer_vanaf_1():
    gegevens = {"station": 1, "nummer": 9, "vraag": "Wie?", "opties": "a\n b \n\nc", "uitleg": ""}
    formulier = OefenvraagFormulier(data={**gegevens, "juist": 3})
    assert formulier.is_valid(), formulier.errors
    vraag = formulier.save()
    assert (vraag.opties, vraag.juist) == (["a", "b", "c"], 2)

    bewerken = OefenvraagFormulier(instance=vraag)
    assert (bewerken.initial["opties"], bewerken.initial["juist"]) == ("a\nb\nc", 3)
    fout = OefenvraagFormulier(data={**gegevens, "nummer": 10, "juist": 4})
    assert not fout.is_valid() and "juist" in fout.errors
