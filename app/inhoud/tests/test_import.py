"""Het importcommando (FR-INH-01) en wat het in de database zet (FR-VRS-01/02, FR-WRD-01)."""

import shutil
from io import StringIO
from pathlib import Path

import pytest
from django.core.exceptions import ValidationError
from django.core.management import CommandError, call_command

from inhoud.models import SOORTEN, Laag, Oefenvraag, Vers, Woord
from inhoud.skill import SKILL

pytestmark = pytest.mark.django_db


def importeer(*args: str) -> str:
    uit = StringIO()
    call_command("importeer_inhoud", *args, stdout=uit)
    return uit.getvalue()


@pytest.fixture
def kopie(tmp_path: Path) -> Path:
    """Een eigen kopie van de skill, om de bron te kunnen veranderen."""
    return shutil.copytree(SKILL, tmp_path / "skill")


def vervang(pad: Path, oud: str, nieuw: str) -> None:
    tekst = pad.read_text(encoding="utf-8")
    assert oud in tekst
    pad.write_text(tekst.replace(oud, nieuw, 1), encoding="utf-8")


@pytest.mark.eis("FR-INH-01", "FR-VRS-01", "FR-VRS-02")
def test_import_zet_43_verzen_met_zes_lagen_in_de_database():
    importeer()
    assert Vers.objects.count() == 43
    assert list(Vers.objects.values_list("code", flat=True)[:3]) == ["D1", "D2", "1"]
    assert Vers.objects.last().code == "SD"
    for vers in Vers.objects.all():
        assert vers.devanagari and vers.transliteratie and vers.vertaling, vers.code
        assert list(vers.lagen.order_by("id").values_list("soort", flat=True)) == SOORTEN
    assert Vers.objects.get(code="21").station == 5
    laag = Laag.objects.get(vers__code="22", soort="verhaal")
    assert laag.bronnen == "V Yuddha"
    assert "Bronnen:" not in laag.tekst
    assert "**Even doen:**" in laag.tekst


@pytest.mark.eis("FR-INH-01")
def test_tweede_import_verandert_niets():
    importeer()
    gewijzigd = sorted(Laag.objects.values_list("id", "gewijzigd"))
    uit = importeer()
    assert "nieuw" not in uit and "bijgewerkt" not in uit
    assert sorted(Laag.objects.values_list("id", "gewijzigd")) == gewijzigd


@pytest.mark.eis("FR-INH-01")
def test_veranderde_bron_werkt_de_database_bij(kopie):
    importeer("--map", str(kopie))
    vervang(kopie / "lagen" / "station-5.md", "een wachter die zijn plek kent", "een nieuwe zin")
    assert "bijgewerkt: 1" in importeer("--map", str(kopie))
    assert "een nieuwe zin" in Laag.objects.get(vers__code="21", soort="stilte").tekst


@pytest.mark.eis("FR-INH-01")
def test_aanpassing_van_loes_wordt_niet_overschreven_zonder_bevestiging(kopie):
    importeer("--map", str(kopie))
    laag = Laag.objects.get(vers__code="21", soort="stilte")
    laag.tekst = "Loes heeft dit aangepast."
    laag.save()

    assert "bijgewerkt" not in importeer("--map", str(kopie))  # bron niet veranderd: blijft staan
    vervang(kopie / "lagen" / "station-5.md", "een wachter die zijn plek kent", "een nieuwe zin")
    uit = importeer("--map", str(kopie))
    assert "overgeslagen: 1" in uit and "laag 21 stilte" in uit
    laag.refresh_from_db()
    assert laag.tekst == "Loes heeft dit aangepast."

    importeer("--map", str(kopie), "--overschrijf")
    laag.refresh_from_db()
    assert "een nieuwe zin" in laag.tekst


@pytest.mark.eis("FR-INH-01")
def test_kapotte_skill_schrijft_niets(kopie):
    vervang(kopie / "lagen" / "station-6.md", "### stilte", "### stil")
    with pytest.raises(CommandError, match="zes lagen"):
        importeer("--map", str(kopie))
    assert not Vers.objects.exists()


@pytest.mark.eis("FR-WRD-01")
def test_woordenlijst_is_doorzoekbaar():
    importeer()
    assert Woord.objects.count() == 47
    hanuman = Woord.objects.zoek("kaak").get()
    assert hanuman.woord == "Hanumāna"
    assert hanuman.verzen == ["18"]
    assert "(18)" not in hanuman.betekenis
    assert Woord.objects.get(woord="Kapīsa").betekenis == "*kapīśa* — heer der apen"
    assert Woord.objects.get(woord="Nau nidhi").verzen == ["31"]
    assert Woord.objects.get(woord="Chalisa").verzen == []


def test_oefenvraag_vraagt_3_tot_5_opties_en_een_bestaand_antwoord():
    vraag = Oefenvraag(station=1, nummer=1, vraag="Wie?", opties=["a", "b"], juist=0)
    with pytest.raises(ValidationError, match="opties"):
        vraag.full_clean()
    vraag.opties, vraag.juist = ["a", "b", "c"], 3
    with pytest.raises(ValidationError, match="juist"):
        vraag.full_clean()
    vraag.juist = 2
    vraag.full_clean()
