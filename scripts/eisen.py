"""Maakt docs/eisen/dekking.md: per eis de tests die hem raken en hun uitkomst (E6).

Gebruik: python scripts/eisen.py <rapport.json van pytest --eisen-rapport>
"""

import json
import re
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs" / "eisen"
_RIJ = re.compile(r"^\|\s*((?:FR|NFR|SEC|KWA|VND)-[A-Z0-9-]+)\s*\|(.*)$")


def lees_eisen(teksten: list[str]) -> dict[str, str]:
    """Eisnummer → prioriteit (M/S/C/W, of leeg als het document geen prioriteit noemt)."""
    eisen = {}
    for tekst in teksten:
        for regel in tekst.splitlines():
            if rij := _RIJ.match(regel):
                cellen = [c.strip() for c in rij.group(2).split("|")]
                eisen[rij.group(1)] = cellen[1] if len(cellen) > 1 and cellen[1] in "MSCW" else ""
    return eisen


def maak_overzicht(eisen: dict[str, str], uitkomsten: dict[str, dict]) -> str:
    per_eis: dict[str, list[tuple[str, str]]] = {}
    for test, gegevens in uitkomsten.items():
        for eis in gegevens["eisen"]:
            per_eis.setdefault(eis, []).append((test, gegevens["uitkomst"]))
    onbekend = sorted(set(per_eis) - set(eisen))
    niet_gedekt = [e for e in eisen if e not in per_eis]
    gedekt = [e for e in eisen if e in per_eis]
    rood = [e for e in gedekt if any(u != "passed" for _, u in per_eis[e])]
    regels = [
        "# Dekking van de eisen",
        "",
        "Gemaakt met `make eisen` (E6); niet met de hand bewerken.",
        "",
        f"**{len(gedekt)} van {len(eisen)} eisen hebben een test; {len(rood)} daarvan hebben een "
        f"test die niet slaagt. Niet gedekt: {len(niet_gedekt)}.**",
        "",
    ]
    if onbekend:
        regels += [
            "## 🔴 Tests met een onbekend eisnummer",
            "",
            *[f"- `{e}`" for e in onbekend],
            "",
        ]
    regels += ["## 🔴 Niet gedekt", "", "| Eis | Prio |", "| --- | --- |"]
    regels += [f"| {e} | {eisen[e]} |" for e in niet_gedekt]
    regels += [
        "",
        "## Gedekt",
        "",
        "| Eis | Prio | Uitkomst | Tests |",
        "| --- | --- | --- | --- |",
    ]
    for e in gedekt:
        tests = per_eis[e]
        teken = "✅" if all(u == "passed" for _, u in tests) else "🔴"
        namen = "<br>".join(f"`{t}` ({u})" for t, u in tests)
        regels.append(f"| {e} | {eisen[e]} | {teken} | {namen} |")
    return "\n".join(regels) + "\n"


def main(rapport: str) -> int:
    # #194: "E[1-5]" miste E6 t/m E9 (en elk later document) — zo bleven eisnummers uit die
    # documenten altijd "onbekend" in dit overzicht, ook als een test ze wel noemde.
    teksten = [p.read_text("utf-8") for p in sorted(DOCS.glob("E*-*.md"))]
    uitkomsten = json.loads(Path(rapport).read_text("utf-8"))
    (DOCS / "dekking.md").write_text(maak_overzicht(lees_eisen(teksten), uitkomsten), "utf-8")
    print(f"Geschreven: {DOCS / 'dekking.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
