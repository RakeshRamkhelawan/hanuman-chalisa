"""Kennisbankoverzicht voor de leraar (#63, FR-KEN-07): klopt met de map, alleen voor leraren."""

import pytest

from begeleiding.tests.test_begeleiding import klas  # noqa: F401  # fixture
from kennis.tests.test_import import importeer, map, nep_embed, schrijf  # noqa: F401  # fixtures
from leerpad.tests.hulp import kort

pytestmark = pytest.mark.django_db


@pytest.mark.eis("FR-KEN-07")
def test_overzicht_klopt_met_de_map(klas, map, nep_embed):  # noqa: F811
    schrijf(map, "commentaar/ring.md", titel="De ring in de mond")
    schrijf(map, "verhaal/sanjivani.md", titel="De berg met kruiden", status="concept")
    schrijf(map, "verhaal/oud.md", titel="Een oude tekst", status="ingetrokken")
    importeer(map)
    # Een gewone leraar, niet de beheerder: de kennisbank hoort bij geen enkele student.
    html = kort(klas["client_lakshmana"].get("/leraar/kennis/"))
    assert "3 documenten" in html and "laatste import" in html
    rijen = {
        pad: rij for rij in html.split("<tr>") for pad in [rij.split("<small>")[-1].split("<")[0]]
    }
    for pad, titel, status, blokken in (
        ("commentaar/ring.md", "De ring in de mond", "goedgekeurd", 1),
        ("verhaal/sanjivani.md", "De berg met kruiden", "concept", 0),
        ("verhaal/oud.md", "Een oude tekst", "ingetrokken", 0),
    ):
        rij = rijen[pad]
        assert (
            titel in rij and status in rij and f'<td data-label="Blokken">{blokken}</td>' in rij
        ), pad
        assert "samenvatting in eigen woorden, met bron" in rij


@pytest.mark.eis("FR-KEN-07", "SEC-TOE-02")
def test_kennisbank_alleen_voor_leraren(client_a, client_leraar):
    assert client_a.get("/leraar/kennis/").status_code == 404
    assert "De kennisbank is nog leeg." in kort(client_leraar.get("/leraar/kennis/"))
