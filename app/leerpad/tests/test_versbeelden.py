"""Een tekening van de innerlijke betekenis bij elk vers (#183)."""

import re
from pathlib import Path

import pytest

from leerpad.tests.hulp import kort, maak_vers

BEELDEN = Path(__file__).resolve().parents[2] / "templates/leerpad/beelden"
CODES = ["D1", "D2", *map(str, range(1, 41)), "SD"]
VERBODEN = re.compile(r"#[0-9a-fA-F]{3,6}\b|rgb\(|style=|<script|\son\w+=|https?://")


@pytest.mark.eis("NFR-GBR-03")
@pytest.mark.parametrize("code", CODES)
def test_elk_vers_heeft_een_tekening_met_beschrijving_en_kern(code):
    html = (BEELDEN / f"{code}.html").read_text(encoding="utf-8")
    assert 'role="img"' in html and 'aria-labelledby="versbeeld-titel"' in html
    assert re.search(r'<title id="versbeeld-titel">\{% translate ".{10,}" %\}</title>', html)
    assert re.search(
        r'<figcaption class="versbeeld__kern">\{% translate ".{5,}" %\}</figcaption>', html
    )
    assert re.findall(r'\sid="([^"]+)"', html) == ["versbeeld-titel"]
    assert not VERBODEN.search(html)


def test_er_zijn_geen_tekeningen_voor_verzen_die_niet_bestaan():
    assert sorted(p.stem for p in BEELDEN.glob("*.html")) == sorted(CODES)


@pytest.mark.django_db
def test_versscherm_toont_de_tekening_en_een_vers_zonder_tekening_niet(client_a, verzen):
    maak_vers("11", 13, 3)
    html = kort(client_a.get("/vers/11/"))
    assert 'class="versbeeld"' in html and "versbeeld__kern" in html
    maak_vers("X1", 20, 3)
    assert 'class="versbeeld"' not in kort(client_a.get("/vers/X1/"))
