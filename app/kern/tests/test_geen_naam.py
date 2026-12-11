"""#174: de naam van de eigenaar staat nergens in de app: niet in schermen, mails of de bronregel
van de gids. Commentaar in code mag haar wel noemen; de privacyverklaring leest de naam uit .env."""

import ast
import re
from pathlib import Path

from kennis import skill
from kennis.documenten import KENNIS

APP = Path(__file__).resolve().parents[2]
NAAM = re.compile(r"\bloes\b", re.IGNORECASE)
VERTALEN = {"_", "gettext", "gettext_lazy", "ngettext", "ngettext_lazy", "pgettext"}


def _code() -> list[Path]:
    uit = {"tests", "migrations", ".venv", "node_modules"}
    return [pad for pad in APP.rglob("*.py") if not uit & set(pad.parts)]


def test_geen_naam_in_templates_en_mails():
    gevonden = [
        str(pad.relative_to(APP))
        for pad in (APP / "templates").rglob("*")
        if pad.is_file() and NAAM.search(pad.read_text(encoding="utf-8"))
    ]
    assert gevonden == []


def test_geen_naam_in_zichtbare_teksten_in_de_code():
    gevonden = []
    for pad in _code():
        for knoop in ast.walk(ast.parse(pad.read_text(encoding="utf-8"))):
            if not isinstance(knoop, ast.Call):
                continue
            if getattr(knoop.func, "id", getattr(knoop.func, "attr", "")) not in VERTALEN:
                continue
            teksten = [a.value for a in knoop.args if isinstance(a, ast.Constant)]
            gevonden += [f"{pad.name}: {t}" for t in teksten if NAAM.search(str(t))]
    assert gevonden == []


def test_geen_naam_in_de_kennisbank_en_de_standaard_van_de_privacyverklaring():
    assert not NAAM.search(f"{skill.GOEDKEURING} {skill.BESTANDEN}")
    # Kop en tekst van elk kennisdocument gaan mee naar de gids en de bronregel.
    met_naam = [p.name for p in KENNIS.rglob("*.md") if NAAM.search(p.read_text(encoding="utf-8"))]
    assert met_naam == []
    instellingen = (APP / "config" / "settings" / "base.py").read_text(encoding="utf-8")
    regel = next(r for r in instellingen.splitlines() if r.startswith("VERANTWOORDELIJKE ="))
    assert not NAAM.search(regel)
