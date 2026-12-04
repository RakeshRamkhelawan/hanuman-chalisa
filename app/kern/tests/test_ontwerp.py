import re
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[2]
E8 = APP.parent / "docs" / "eisen" / "E8-ontwerpsysteem.md"

# Elke pagina telt mee in de snelheidslimiet, en die staat in de databasecache.
pytestmark = pytest.mark.django_db

# Een bron van buiten: http(s):// of // in src, href, action of url(...). Een xmlns is geen bron.
EXTERN = re.compile(
    r"""(?:\b(?:src|href|action)\s*=\s*["']|url\(\s*["']?)\s*(?:https?:)?//""", re.I
)


def test_voorbeeld_gebruikt_basissjabloon(client):
    antwoord = client.get("/voorbeeld")
    assert antwoord.status_code == 200
    gebruikt = {t.name for t in antwoord.templates}
    assert {"basis.html", "kern/navigatie.html", "kern/icoon.html"} <= gebruikt
    html = antwoord.content.decode()
    assert '<html lang="nl">' in html
    assert 'lang="hi"' in html
    assert 'aria-current="page"' in html


@pytest.mark.eis("SEC-HDR-05", "NFR-PRV-03")
def test_geen_externe_bronnen_in_templates_en_statische_bestanden():
    bestanden = [
        *APP.joinpath("templates").rglob("*.html"),
        *APP.joinpath("static").rglob("*.css"),
        *APP.joinpath("static").rglob("*.svg"),
    ]
    assert bestanden
    fouten = [str(b) for b in bestanden if EXTERN.search(b.read_text(encoding="utf-8"))]
    assert fouten == []


def test_controle_op_externe_bronnen_vindt_ze_ook():
    assert EXTERN.search('<link href="https://fonts.googleapis.com/css2">')
    assert EXTERN.search("src: url(//cdn.example.org/a.woff2)")
    assert not EXTERN.search('<svg xmlns="http://www.w3.org/2000/svg">')
    assert not EXTERN.search('src: url("../fonts/a.woff2")')


def test_tokens_volgen_e8():
    e8: dict[str, str] = {}
    for regel in E8.read_text(encoding="utf-8").splitlines():
        cellen = regel.split("|")
        if len(cellen) > 2:
            namen = re.findall(r"`(--kleur-[a-z-]+)`", cellen[1])
            e8.update(zip(namen, re.findall(r"`(#[0-9A-Fa-f]{6})`", cellen[2]), strict=True))
    tokens = dict(
        re.findall(
            r"(--kleur-[a-z-]+):\s*(#[0-9A-Fa-f]{6})",
            (APP / "static/css/tokens.css").read_text(encoding="utf-8"),
        )
    )
    assert len(e8) == 24
    assert tokens == e8


def test_geen_kleurcodes_buiten_tokens():
    """STD-12: kleurcodes staan alleen in tokens.css."""
    css = [p for p in APP.joinpath("static").rglob("*.css") if p.name != "tokens.css"]
    fouten = [
        p.name for p in css if re.search(r"#[0-9A-Fa-f]{3,6}\b", p.read_text(encoding="utf-8"))
    ]
    assert fouten == []
