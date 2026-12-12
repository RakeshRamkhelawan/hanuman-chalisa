import pytest

from scripts.eisen import DOCS, lees_eisen, maak_overzicht

E1 = "| Nr | Eis | Prio |\n| FR-A-01 | Iets | M |\n| FR-A-02 | Nog iets | S |\n"
E3 = "| Nr | Eis | Toetsbaar als |\n| NFR-B-01 | Snel | Meting |\n"


@pytest.mark.eis("KWA-07")
def test_lees_eisen_met_en_zonder_prioriteit():
    assert lees_eisen([E1, E3]) == {"FR-A-01": "M", "FR-A-02": "S", "NFR-B-01": ""}


@pytest.mark.eis("KWA-07")
def test_overzicht_noemt_ongedekt_rood_en_onbekend():
    eisen = lees_eisen([E1, E3])
    uitkomsten = {
        "t.py::a": {"eisen": ["FR-A-01"], "uitkomst": "passed"},
        "t.py::b": {"eisen": ["FR-A-02", "FR-X-99"], "uitkomst": "failed"},
    }
    tekst = maak_overzicht(eisen, uitkomsten)
    assert "**2 van 3 eisen hebben een test; 1 daarvan" in tekst
    assert "| NFR-B-01 |  |" in tekst.split("## Gedekt", maxsplit=1)[0]
    assert "`FR-X-99`" in tekst
    assert "| FR-A-01 | M | ✅ |" in tekst
    assert "| FR-A-02 | S | 🔴 |" in tekst


@pytest.mark.eis("KWA-07")
def test_e6_tot_en_met_e9_tellen_ook_mee():
    """Regressie #194: `E[1-5]-*.md` miste E6 t/m E9 (en elk later document), en het voorvoegsel
    "VND-" (E9) ontbrak in `_RIJ`; samen bleef zo'n eis altijd "onbekend" in
    `docs/eisen/dekking.md`, ook als een test hem noemde."""
    teksten = [p.read_text("utf-8") for p in sorted(DOCS.glob("E*-*.md"))]
    eisen = lees_eisen(teksten)
    assert "VND-TEC-01" in eisen
