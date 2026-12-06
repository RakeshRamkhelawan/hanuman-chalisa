"""Het importcommando van de kennisbank (FR-KEN-01/02/03/06/08, SEC-KEN-04). Mistral wordt nooit
echt aangeroepen: `nep_embed` geeft vaste vectoren en telt wat er naartoe zou gaan."""

from io import StringIO
from pathlib import Path

import httpx
import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from kennis import documenten
from kennis.models import AFMETING, Blok, Document, Koppeling

pytestmark = pytest.mark.django_db

KOP = {
    "titel": "De ring in de mond",
    "bron": "Swami Jyotirmayananda, samengevat",
    "auteur_traditie": "Jyotirmayananda",
    "soort": "commentaar",
    "licentie": "samenvatting",
    "verzen": "[19]",
    "personen": "[Hanuman, Rama]",
    "themas": "[de Naam]",
    "status": "goedgekeurd",
    "goedgekeurd_door": "Loes",
    "goedgekeurd_op": "2026-12-06",
}


@pytest.fixture
def map(tmp_path: Path) -> Path:
    kennis = tmp_path / "kennis"
    kennis.mkdir()
    (kennis / "README.md").write_text("# Kennis\n", encoding="utf-8")
    return kennis


@pytest.fixture
def nep_embed(monkeypatch) -> list[str]:
    verstuurd: list[str] = []

    def embed(teksten: list[str]) -> list[list[float]]:
        verstuurd.extend(teksten)
        return [[len(t) % 10 / 10] * AFMETING for t in teksten]

    monkeypatch.setattr("kennis.management.commands.importeer_kennis.embed", embed)
    return verstuurd


def schrijf(
    map: Path, naam: str, tekst: str = "De ring in de mond is de Naam.", **kop: str
) -> Path:
    velden = {**KOP, **kop}
    regels = [f"{k}: {v}" for k, v in velden.items() if v is not None]
    pad = map / naam
    pad.parent.mkdir(parents=True, exist_ok=True)
    pad.write_text("---\n" + "\n".join(regels) + "\n---\n\n" + tekst + "\n", encoding="utf-8")
    return pad


def importeer(map: Path) -> tuple[str, str]:
    uit, fout = StringIO(), StringIO()
    lege_skill = map.parent / "lege-skill"
    lege_skill.mkdir(exist_ok=True)
    call_command(
        "importeer_kennis", "--map", str(map), "--skill", str(lege_skill), stdout=uit, stderr=fout
    )
    return uit.getvalue().strip(), fout.getvalue()


@pytest.mark.django_db
@pytest.mark.eis("FR-KEN-03")
def test_niet_bestaande_map_wist_de_kennisbank_niet(map, nep_embed):
    schrijf(map, "a.md")
    importeer(map)
    for opties in (["--map", str(map.parent / "kennnis")], ["--skill", str(map.parent / "skil")]):
        with pytest.raises(CommandError, match="bestaat niet"):
            call_command("importeer_kennis", *opties)
    assert Document.objects.count() == 1


@pytest.mark.eis("FR-KEN-03", "FR-KEN-06")
def test_goedgekeurd_document_krijgt_blokken_met_koppelingen(map, nep_embed):
    schrijf(map, "commentaar/ring.md")
    assert importeer(map)[0] == "nieuw: 1"
    document = Document.objects.get()
    assert (document.pad, document.licentie, document.goedgekeurd_door) == (
        "commentaar/ring.md",
        "samenvatting",
        "Loes",
    )
    blok = Blok.objects.get()
    assert blok.tekst == "De ring in de mond is de Naam." and len(blok.embedding) == AFMETING
    assert set(blok.koppelingen.values_list("soort", "waarde")) == {
        ("vers", "19"),
        ("persoon", "Hanuman"),
        ("persoon", "Rama"),
        ("thema", "de Naam"),
    }
    assert Koppeling.objects.filter(soort="vers", waarde="19").count() == 1


@pytest.mark.eis("FR-KEN-03")
def test_twee_keer_importeren_verandert_niets(map, nep_embed):
    schrijf(map, "ring.md")
    importeer(map)
    voor = list(Blok.objects.values_list("id", "gewijzigd"))
    nep_embed.clear()
    assert importeer(map)[0] == "ongewijzigd: 1"
    assert list(Blok.objects.values_list("id", "gewijzigd")) == voor
    assert nep_embed == []


@pytest.mark.eis("FR-KEN-03")
def test_alleen_het_gewijzigde_document_wordt_opnieuw_ingelezen(map, nep_embed):
    schrijf(map, "ring.md")
    schrijf(map, "sprong.md", tekst="Hij springt over de oceaan.")
    importeer(map)
    nep_embed.clear()
    schrijf(map, "sprong.md", tekst="Hij springt, met de ring in zijn mond.")
    assert importeer(map)[0] == "bijgewerkt: 1, ongewijzigd: 1"
    assert nep_embed == ["Hij springt, met de ring in zijn mond."]


@pytest.mark.eis("FR-KEN-03")
def test_verwijderd_document_verdwijnt(map, nep_embed):
    pad = schrijf(map, "ring.md")
    importeer(map)
    pad.unlink()
    assert importeer(map)[0] == "verwijderd: 1"
    assert not Document.objects.exists() and not Blok.objects.exists()


@pytest.mark.eis("FR-KEN-02", "SEC-KEN-04")
def test_concept_krijgt_geen_blokken_en_gaat_niet_naar_mistral(map, nep_embed):
    schrijf(map, "ring.md", status="concept", goedgekeurd_door="", goedgekeurd_op="")
    importeer(map)
    assert Document.objects.get().status == "concept"
    assert not Blok.objects.exists() and nep_embed == []


@pytest.mark.eis("FR-KEN-02")
def test_ingetrokken_document_verliest_zijn_blokken(map, nep_embed):
    schrijf(map, "ring.md")
    importeer(map)
    schrijf(map, "ring.md", status="ingetrokken")
    importeer(map)
    assert Document.objects.get().status == "ingetrokken" and not Blok.objects.exists()


@pytest.mark.eis("FR-KEN-01", "FR-KEN-08")
@pytest.mark.parametrize(
    ("kop", "melding"),
    [
        ({"licentie": None}, "ontbreekt in de kop: licentie"),
        ({"bron": "''"}, "leeg in de kop: bron"),
        ({"licentie": "boek"}, "licentie 'boek' is niet toegestaan"),
        ({"goedgekeurd_op": ""}, "zonder goedgekeurd_door en een datum"),
        ({"verzen": "19"}, "geen lijst: verzen"),
    ],
)
def test_document_met_onjuiste_kop_wordt_niet_ingelezen(map, nep_embed, kop, melding):
    schrijf(map, "ring.md", **kop)
    uit, fout = importeer(map)
    assert uit == "niet ingelezen: 1" and melding in fout and "ring.md" in fout
    assert not Document.objects.exists() and nep_embed == []


@pytest.mark.eis("FR-KEN-08")
def test_eerdere_versie_verdwijnt_als_de_licentie_niet_meer_klopt(map, nep_embed):
    schrijf(map, "ring.md")
    importeer(map)
    schrijf(map, "ring.md", licentie="boek")
    assert importeer(map)[0] == "niet ingelezen: 1, verwijderd: 1"
    assert not Document.objects.exists()


def test_zonder_kop_of_tekst_wordt_niet_ingelezen(map, nep_embed):
    (map / "los.md").write_text("Alleen tekst.\n", encoding="utf-8")
    schrijf(map, "leeg.md", tekst="")
    fout = importeer(map)[1]
    assert "los.md: geen kop" in fout and "leeg.md: geen tekst" in fout


def test_mislukte_aanroep_van_mistral_laat_de_oude_versie_staan(map, nep_embed, monkeypatch):
    schrijf(map, "ring.md")
    importeer(map)

    def kapot(teksten: list[str]) -> list[list[float]]:
        raise httpx.ConnectError("geen verbinding")

    monkeypatch.setattr("kennis.management.commands.importeer_kennis.embed", kapot)
    schrijf(map, "ring.md", tekst="Een nieuwe tekst.")
    uit, fout = importeer(map)
    assert uit == "niet ingelezen: 1" and "Mistral Embed: geen verbinding" in fout
    assert Blok.objects.get().tekst == "De ring in de mond is de Naam."


def test_lege_map_meldt_dat_er_niets_is(map):
    assert importeer(map)[0].startswith("Geen kennisdocumenten")


@pytest.mark.eis("FR-KEN-03")
def test_knippen_geeft_overlappende_blokken_die_alles_dekken(settings):
    settings.KENNIS_BLOK_TOKENS, settings.KENNIS_OVERLAP_TOKENS = 40, 8  # 30 woorden, stap 24
    woorden = [f"w{i}" for i in range(100)]
    blokken = [b.split() for b in documenten.knip(" ".join(woorden))]
    assert all(len(b) <= 30 for b in blokken)
    assert blokken[0][-6:] == blokken[1][:6]  # 8 tokens overlap ≈ 6 woorden
    assert blokken[0][0] == "w0" and blokken[-1][-1] == "w99"
    assert documenten.knip("kort") == ["kort"]


@pytest.mark.eis("SEC-KEN-04")
def test_embed_stuurt_alleen_de_teksten_naar_mistral(settings, monkeypatch):
    settings.MISTRAL_API_KEY = "test-sleutel"
    settings.MISTRAL_BASE_URL = "https://mistral.test/v1"
    verzoeken = []

    def post(url: str, **kwargs: object) -> httpx.Response:
        verzoeken.append((url, kwargs["json"]))
        data = [{"index": 1, "embedding": [2.0]}, {"index": 0, "embedding": [1.0]}]
        return httpx.Response(200, json={"data": data}, request=httpx.Request("POST", url))

    monkeypatch.setattr(documenten.httpx, "post", post)
    assert documenten.embed(["a", "b"]) == [[1.0], [2.0]]
    assert verzoeken == [
        ("https://mistral.test/v1/embeddings", {"model": "mistral-embed", "input": ["a", "b"]})
    ]


def test_embed_zonder_sleutel_geeft_een_duidelijke_fout(settings):
    settings.MISTRAL_API_KEY = ""
    with pytest.raises(ValueError, match="MISTRAL_API_KEY ontbreekt"):
        documenten.embed(["a"])
