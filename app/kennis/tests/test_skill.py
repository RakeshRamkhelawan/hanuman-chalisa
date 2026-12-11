"""De skill als eerste kennis (FR-KEN-06/09, #60): per vers geknipt en gekoppeld. Mistral wordt
nooit echt aangeroepen."""

import re
from io import StringIO
from pathlib import Path

import httpx
import pytest
from django.core.management import call_command

from inhoud.skill import SKILL
from kennis import documenten
from kennis.documenten import controleer_kop
from kennis.models import AFMETING, Blok, Document
from kennis.skill import BESTANDEN, UITGESLOTEN, lees_skill

TEKST = """# Tekst

Inleiding bij de tekst.

## Chaupai's

**19**
Met de ring van de Heer in de mond sprong hij over de oceaan.

---

**20**
Elke moeilijke taak wordt licht.
"""
COMMENTAREN = """# Commentaren

Citeer nooit lang.

## Per vers

**19** — RB: de ring is de Naam.

**25–26** — RB: bescherming.

## Verder zoeken

Vraagt de gebruiker iets anders: zoek op het web.
"""
EPISODES = """# Episodes

Uitleg bij de tabel.

| Vers | Episode | Waar |
|---|---|---|
| 19 | De zegelring voor Sita | V Kishkindha |
| 9, 19 | Lanka | V Sundara |
| 20 | Een andere episode | Vk |
"""


@pytest.fixture
def skill(tmp_path: Path) -> Path:
    references = tmp_path / "skill" / "references"
    references.mkdir(parents=True)
    for naam, tekst in [
        ("tekst.md", TEKST),
        ("commentaren.md", COMMENTAREN),
        ("episodes.md", EPISODES),
    ]:
        (references / naam).write_text(tekst, encoding="utf-8")
    return tmp_path / "skill"


@pytest.fixture
def nep_embed(monkeypatch) -> list[str]:
    verstuurd: list[str] = []

    def embed(teksten: list[str]) -> list[list[float]]:
        verstuurd.extend(teksten)
        return [[0.5] * AFMETING for _ in teksten]

    monkeypatch.setattr("kennis.management.commands.importeer_kennis.embed", embed)
    return verstuurd


def importeer(skill: Path) -> str:
    uit = StringIO()
    leeg = skill.parent / "kennis"
    leeg.mkdir(exist_ok=True)
    call_command("importeer_kennis", "--map", str(leeg), "--skill", str(skill), stdout=uit)
    return uit.getvalue().strip()


@pytest.mark.django_db
@pytest.mark.eis("FR-KEN-06", "FR-KEN-09")
def test_filter_op_vers_geeft_alleen_de_stukken_over_dat_vers(skill, nep_embed):
    importeer(skill)
    teksten = set(
        Blok.objects.filter(koppelingen__soort="vers", koppelingen__waarde="19").values_list(
            "tekst", flat=True
        )
    )
    assert teksten == {
        "**19**\nMet de ring van de Heer in de mond sprong hij over de oceaan.",
        "**19** — RB: de ring is de Naam.",
        "| 19 | De zegelring voor Sita | V Kishkindha |",
        "| 9, 19 | Lanka | V Sundara |",
    }
    assert Blok.objects.filter(koppelingen__waarde="25").get().tekst.startswith("**25–26**")
    assert Blok.objects.filter(koppelingen__waarde="26").exists()


@pytest.mark.django_db
@pytest.mark.eis("FR-KEN-09")
def test_skill_is_goedgekeurd_met_licentie_en_zonder_aanwijzingen_aan_de_ai(skill, nep_embed):
    importeer(skill)
    documenten = Document.objects.filter(pad__startswith="skill/references/commentaren.md")
    assert {(d.licentie, d.status, d.goedgekeurd_door) for d in documenten} == {
        ("samenvatting", "goedgekeurd", "de beheerder")
    }
    assert documenten.get(titel="Commentaren — vers 19")
    alles = " ".join(Blok.objects.values_list("tekst", flat=True))
    assert "Citeer nooit" not in alles and "zoek op het web" not in alles
    assert "Inleiding bij de tekst" in alles  # tekst.md heeft geen uitgesloten inleiding


@pytest.mark.django_db
@pytest.mark.eis("FR-KEN-03")
def test_skill_twee_keer_inlezen_verandert_niets(skill, nep_embed):
    eerste = importeer(skill)
    nep_embed.clear()
    assert importeer(skill) == eerste.replace("nieuw", "ongewijzigd")
    assert nep_embed == []


@pytest.mark.eis("FR-KEN-09")
def test_alle_referentiebestanden_van_de_echte_skill_worden_ingelezen():
    stukken = lees_skill(SKILL)
    namen = {d["pad"].split("/")[-1].split("#")[0] for d in stukken}
    assert namen == set(BESTANDEN) == {p.name for p in (SKILL / "references").glob("*.md")}
    assert len({d["pad"] for d in stukken}) == len(stukken)
    for d in stukken:
        controleer_kop(d["kop"])
    alle_verzen = {"D1", "D2", "SD", *map(str, range(1, 41))}
    for naam in ["tekst.md", "commentaren.md"]:
        gekoppeld = {v for d in stukken if naam in d["pad"] for v in d["kop"]["verzen"]}
        assert gekoppeld == alle_verzen, naam


def test_elke_uitsluiting_bestaat_nog_in_de_skill():
    """Een hernoemd kopje zou een aanwijzing aan de AI ongemerkt in de kennis laten komen."""
    for naam, kopje in UITGESLOTEN:
        tekst = (SKILL / "references" / naam).read_text(encoding="utf-8")
        assert not kopje or re.search(f"^## {re.escape(kopje)}$", tekst, re.M), (naam, kopje)


def test_embed_wacht_en_probeert_opnieuw_bij_te_veel_aanvragen(settings, monkeypatch):
    settings.MISTRAL_API_KEY = "test-sleutel"
    antwoorden = [429, 429, 200]
    gewacht = []

    def post(url: str, **kwargs: object) -> httpx.Response:
        status = antwoorden.pop(0)
        data = {"data": [{"index": 0, "embedding": [1.0]}]}
        return httpx.Response(status, json=data, request=httpx.Request("POST", url))

    monkeypatch.setattr(documenten.httpx, "post", post)
    monkeypatch.setattr(documenten.time, "sleep", gewacht.append)
    assert documenten.embed(["a"]) == [[1.0]]
    assert gewacht == [1, 2]
