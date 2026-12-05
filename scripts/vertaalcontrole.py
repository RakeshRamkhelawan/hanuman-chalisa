"""KWA-13: geen vaste teksten buiten de vertaalbestanden (FR-INH-04, ADR 0021).

Templates: zichtbare tekst moet in {% translate %} of {% blocktranslate %} staan.
Python: tekst voor gebruikers (labels, meldingen, foutteksten) moet via gettext lopen.
"""

import ast
import re
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"

_TEMPLATE_WEG = [
    re.compile(r"{%\s*comment\s*%}.*?{%\s*endcomment\s*%}", re.S),
    re.compile(r"{%\s*blocktrans(late)?\b.*?{%\s*endblocktrans(late)?\s*%}", re.S),
    re.compile(r"{#.*?#}", re.S),
    re.compile(r"{%.*?%}", re.S),
    re.compile(r"{{.*?}}", re.S),
    re.compile(r"<(script|style)\b.*?</\1>", re.S | re.I),
    re.compile(r"<!--.*?-->", re.S),
    re.compile(r"<[^>]*>", re.S),
    re.compile(r"&[a-z]+;|&#\d+;", re.I),
]
# Gebruikerstekst als trefwoord, in ValidationError of als laatste argument van messages.*;
# logger.error("...") is voor de beheerder en blijft onvertaald.
_TREFWOORDEN = {"verbose_name", "verbose_name_plural", "help_text", "label", "empty_label"}
_MELDINGEN = {"success", "info", "warning", "error", "add_message"}


def controleer_template(tekst: str) -> list[str]:
    for patroon in _TEMPLATE_WEG:
        tekst = patroon.sub(" ", tekst)
    return [regel.strip() for regel in tekst.splitlines() if re.search(r"[^\W\d_]{2,}", regel)]


def _is_tekst(knoop: ast.expr) -> bool:
    return (
        isinstance(knoop, ast.Constant)
        and isinstance(knoop.value, str)
        and bool(knoop.value.strip())
    )


def controleer_python(bron: str) -> list[int]:
    regels = []
    for knoop in ast.walk(ast.parse(bron)):
        if not isinstance(knoop, ast.Call):
            continue
        naam = getattr(knoop.func, "attr", None) or getattr(knoop.func, "id", None)
        via_messages = getattr(getattr(knoop.func, "value", None), "id", None) == "messages"
        if knoop.args and (
            (naam == "ValidationError" and _is_tekst(knoop.args[0]))
            or (naam in _MELDINGEN and via_messages and _is_tekst(knoop.args[-1]))
        ):
            regels.append(knoop.lineno)
        regels += [
            k.value.lineno for k in knoop.keywords if k.arg in _TREFWOORDEN and _is_tekst(k.value)
        ]
    return sorted(regels)


def main() -> int:
    fouten = []
    for pad in sorted(APP.rglob("*.html")):
        fouten += [
            f"{pad.relative_to(APP)}: {t}" for t in controleer_template(pad.read_text("utf-8"))
        ]
    for pad in sorted(APP.rglob("*.py")):
        if "tests" in pad.parts or "migrations" in pad.parts:
            continue
        fouten += [f"{pad.relative_to(APP)}:{r}" for r in controleer_python(pad.read_text("utf-8"))]
    for fout in fouten:
        print(f"Vaste tekst buiten vertaling: {fout}")
    return 1 if fouten else 0


if __name__ == "__main__":
    sys.exit(main())
