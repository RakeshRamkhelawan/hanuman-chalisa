"""De bestandsvorm van de leerinhoud in `skill/` (ADR 0009, 0034): `lees_*` voor de import,
`schrijf_*` voor de export (P15). Wat `schrijf_*` maakt, leest `lees_*` weer als dezelfde inhoud."""

import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from django.conf import settings

from inhoud.models import SOORTEN

SKILL = Path(settings.BASE_DIR).parent / "skill"  # in het image: /skill

_VERSKOP = re.compile(r"^\*\*(D1|D2|SD|\d{1,2})\*\*$", re.M)
_WOORD = re.compile(r"^- \*\*(?P<woord>.+?)\*\*(?: \(\*(?P<sanskriet>[^*]+)\*\))? — (?P<rest>.+)$")
_SLOT = re.compile(r"\s*\(([^()]*)\)\.?$")
_VERSCODE = re.compile(r"\b(D1|D2|SD|\d{1,2})\b")
_VRAAGKOP = re.compile(r"^## (\d+)$", re.M)
_OPTIE = re.compile(r"^- \[( |x)\] (.+)$", re.M)


def lees_lagen(pad: Path) -> dict[str, dict[str, str]]:
    """`skill/lagen/station-<n>.md` als {vers: {soort: tekst}}, in de volgorde van het bestand."""
    verzen = {}
    for blok in re.split(r"^## ", pad.read_text(encoding="utf-8"), flags=re.M)[1:]:
        code, rest = blok.split("\n", 1)
        lagen = {}
        for laag in re.split(r"^### ", rest, flags=re.M)[1:]:
            soort, tekst = laag.split("\n", 1)
            lagen[soort.strip()] = tekst.strip()
        verzen[code.strip()] = lagen
    return verzen


def splits_bronnen(tekst: str) -> tuple[str, str]:
    """De laatste regel `Bronnen: …` gaat naar het veld bronnen (`skill/lagen/README.md`)."""
    kop, _, laatste = tekst.rpartition("\n")
    if laatste.startswith("Bronnen:"):
        return kop.rstrip(), laatste.removeprefix("Bronnen:").strip()
    return tekst, ""


def _lagen_per_vers(skill: Path) -> tuple[dict[str, int], dict[str, dict[str, str]]]:
    station_van, lagen_van = {}, {}
    for pad in sorted((skill / "lagen").glob("station-*.md")):
        for code, lagen in lees_lagen(pad).items():
            station_van[code] = int(pad.stem.removeprefix("station-"))
            lagen_van[code] = lagen
    return station_van, lagen_van


def lees_verzen(skill: Path) -> list[dict]:
    """De 43 verzen uit `references/tekst.md`, met station en lagen uit `lagen/`."""
    delen = _VERSKOP.split((skill / "references" / "tekst.md").read_text(encoding="utf-8"))
    station_van, lagen_van = _lagen_per_vers(skill)
    verzen = []
    for volgorde, (code, blok) in enumerate(zip(delen[1::2], delen[2::2], strict=True), start=1):
        if code not in station_van or list(lagen_van[code]) != SOORTEN:
            raise ValueError(f"Vers {code}: niet in een station, of niet precies de zes lagen.")
        verzen.append(
            {
                "code": code,
                "volgorde": volgorde,
                "station": station_van[code],
                **_versvelden(_splits_versblok(blok)[1]),
                "lagen": {soort: splits_bronnen(t) for soort, t in lagen_van[code].items()},
            }
        )
    if len(verzen) != 43 or set(station_van) != {v["code"] for v in verzen}:
        raise ValueError(f"Verwacht 43 verzen, met elk een station; gevonden: {len(verzen)}.")
    return verzen


def _splits_versblok(blok: str) -> tuple[str, str, str]:
    """Het blok na `**code**`: (witruimte ervoor, de versalinea, de rest van het blok)."""
    inhoud = blok.lstrip("\n")
    alinea, scheiding, rest = inhoud.partition("\n\n")
    kern = alinea.rstrip()
    return blok[: len(blok) - len(inhoud)], kern, alinea[len(kern) :] + scheiding + rest


def _versvelden(alinea: str) -> dict[str, str]:
    regels = alinea.splitlines()
    eerste = next(i for i, r in enumerate(regels) if r.startswith("*"))
    laatste = next(i for i, r in enumerate(regels) if i >= eerste and r.endswith("*"))
    return {
        "devanagari": "\n".join(regels[:eerste]),
        "transliteratie": "\n".join(regels[eerste : laatste + 1]).strip("*"),
        "vertaling": " ".join(regels[laatste + 1 :]),
    }


def _lees_woordregel(regel: str) -> dict | None:
    """Verzen komen uit het haakje aan het eind, vóór een eventuele puntkomma:
    "(31; lijsten verschillen)" geeft vers 31."""
    if not (treffer := _WOORD.match(regel)):
        return None
    rest = treffer["rest"]
    betekenis, verzen = rest.rstrip("."), []
    if slot := _SLOT.search(rest):
        codes, _, opmerking = slot[1].partition(";")
        gevonden = _VERSCODE.findall(codes)
        if gevonden and not _VERSCODE.sub("", codes).strip(" ,"):
            verzen = gevonden
            betekenis = rest[: slot.start()] + (f" ({opmerking.strip()})" if opmerking else "")
    if treffer["sanskriet"]:
        betekenis = f"*{treffer['sanskriet']}* — {betekenis}"
    return {"woord": treffer["woord"], "betekenis": betekenis, "verzen": verzen}


def lees_woorden(skill: Path) -> list[dict]:
    """De woorden uit `references/woordenlijst.md`."""
    regels = (skill / "references" / "woordenlijst.md").read_text(encoding="utf-8").splitlines()
    return [w for regel in regels if (w := _lees_woordregel(regel))]


def lees_oefenvragen(skill: Path) -> list[dict]:
    """`oefenvragen/station-<n>.md`: per `## <nummer>` de vraag, opties als `- [ ]`/`- [x]`
    en `**Uitleg:** …` (`skill/oefenvragen/README.md`)."""
    vragen = []
    for pad in sorted((skill / "oefenvragen").glob("station-*.md")):
        station = int(pad.stem.removeprefix("station-"))
        blokken = _VRAAGKOP.split(pad.read_text(encoding="utf-8"))[1:]
        if not 5 <= len(blokken) // 2 <= 10:
            raise ValueError(f"{pad.name}: verwacht 5 tot 10 vragen.")
        for nummer, blok in zip(blokken[::2], blokken[1::2], strict=True):
            opties = _OPTIE.findall(blok)
            vraag = blok.split("\n- [", 1)[0].strip()
            _, _, uitleg = blok.partition("**Uitleg:**")
            if not 3 <= len(opties) <= 5 or [k for k, _ in opties].count("x") != 1 or not vraag:
                raise ValueError(f"{pad.name} vraag {nummer}: 3 tot 5 opties, precies één [x].")
            vragen.append(
                {
                    "station": station,
                    "nummer": int(nummer),
                    "vraag": vraag,
                    "opties": [tekst for _, tekst in opties],
                    "juist": [k for k, _ in opties].index("x"),
                    "uitleg": uitleg.strip(),
                }
            )
    return vragen


def schrijf_lagen(kop: str, verzen: dict[str, dict[str, tuple[str, str]]]) -> str:
    """Een heel `lagen/station-<n>.md`: {vers: {soort: (tekst, bronnen)}}, onder de kopregel."""
    delen = [kop, ""]
    for code, lagen in verzen.items():
        delen += [f"## {code}", ""]
        for soort, (tekst, bronnen) in lagen.items():
            delen += [
                f"### {soort}",
                "",
                tekst + (f"\n\nBronnen: {bronnen}" if bronnen else ""),
                "",
            ]
    return "\n".join(delen)


def schrijf_oefenvragen(kop: str, vragen: Sequence[Mapping[str, Any]]) -> str:
    """Een heel `oefenvragen/station-<n>.md`, in de vorm van `oefenvragen/README.md`."""
    delen = [kop, ""]
    for v in vragen:
        opties = [f"- [{'x' if i == v['juist'] else ' '}] {o}" for i, o in enumerate(v["opties"])]
        delen += [f"## {v['nummer']}", "", v["vraag"], "", *opties, ""]
        if v["uitleg"]:
            delen += [f"**Uitleg:** {v['uitleg']}", ""]
    return "\n".join(delen)


def schrijf_verzen(tekst: str, verzen: dict[str, dict[str, str]]) -> str:
    """`references/tekst.md` met de versvelden uit de database. Een vers dat niet veranderd is,
    blijft letterlijk staan, met de regelafbreking van de vertaling."""
    delen = _VERSKOP.split(tekst)
    for i in range(1, len(delen), 2):
        voor, alinea, na = _splits_versblok(delen[i + 1])
        nieuw = verzen[delen[i]]
        if _versvelden(alinea) != nieuw:
            alinea = f"{nieuw['devanagari']}\n*{nieuw['transliteratie']}*\n{nieuw['vertaling']}"
        delen[i : i + 2] = [f"**{delen[i]}**", voor + alinea + na]
    return "".join(delen)


_TOEGEVOEGD = "## Toegevoegd in de app"


def _woordregel(w: Mapping[str, Any]) -> str:
    betekenis, sanskriet = w["betekenis"], ""
    if treffer := re.match(r"\*([^*]+)\* — (.+)$", betekenis, re.S):
        sanskriet, betekenis = f" (*{treffer[1]}*)", treffer[2]
    verzen = f" ({', '.join(map(str, w['verzen']))})" if w["verzen"] else ""
    return f"- **{w['woord']}**{sanskriet} — {betekenis}{verzen}."


def schrijf_woorden(tekst: str, woorden: Sequence[Mapping[str, Any]]) -> str:
    """`references/woordenlijst.md` met de woorden uit de database. Een ongewijzigd woord blijft
    letterlijk staan; een verwijderd woord verdwijnt; een nieuw woord komt onder `_TOEGEVOEGD`."""
    over = {w["woord"]: w for w in woorden}
    regels = []
    for regel in tekst.splitlines():
        if (oud := _lees_woordregel(regel)) is None:
            regels.append(regel)
        elif (nieuw := over.pop(oud["woord"], None)) is not None:
            regels.append(regel if oud == nieuw else _woordregel(nieuw))
    if over:
        regels += [] if _TOEGEVOEGD in regels else ["", _TOEGEVOEGD]
        regels += [_woordregel(w) for w in over.values()]
    return "\n".join(regels) + "\n"
