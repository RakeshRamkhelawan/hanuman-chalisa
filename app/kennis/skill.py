"""De referentiebestanden van de skill als eerste kennis (FR-KEN-06/09, #60).

Vaste toewijzing in plaats van een kop: elk bestand krijgt hier zijn bron en licentie, en wordt
geknipt per vers (een regel die met `**19**` begint), per tabelrij (episodes) of anders per kopje.
Zo blijft `skill/` de enige bron, en geeft een filter op vers alleen de stukken over dat vers.
"""

import hashlib
import re
from datetime import date
from pathlib import Path

GOEDKEURING = {  # akkoord van Loes op de pull request van #60 (P18)
    "status": "goedgekeurd",
    "goedgekeurd_door": "de beheerder",  # geen naam in de app (#174)
    "goedgekeurd_op": date(2026, 12, 6),
}
_EIGEN = ("eigen-tekst", "Hanuman Chalisa-skill, eigen tekst", "hanumanchalisa.nl")
BESTANDEN = {  # naam: (soort, licentie, bron, auteur_traditie, per tabelrij)
    "tekst.md": (
        "uitleg",
        "eigen-tekst",
        "Tulsidas (publiek domein), met eigen Nederlandse werkvertaling",
        "Tulsidas",
        False,
    ),
    "commentaren.md": (
        "commentaar",
        "samenvatting",
        "Rambhadracharya, Jyotirmayananda, Lutgendorf e.a., in eigen woorden; zie bronnen.md",
        "Rambhadracharya, Jyotirmayananda, Lutgendorf e.a.",
        False,
    ),
    "episodes.md": (
        "verhaal",
        "samenvatting",
        "Valmiki Ramayana, Ramcharitmanas en volkstraditie, in eigen woorden",
        "Valmiki, Tulsidas, volkstraditie",
        True,
    ),
    "contemplatie.md": ("les", *_EIGEN, False),
    "recitatie.md": ("les", *_EIGEN, False),
    "woordenlijst.md": ("uitleg", *_EIGEN, False),
    "bronnen.md": ("achtergrond", *_EIGEN, False),
}
UITGESLOTEN = {  # (bestand, kopje; "" = vóór het eerste kopje): aanwijzingen aan de AI (P18)
    ("commentaren.md", ""),
    ("commentaren.md", "Verder zoeken"),
    ("episodes.md", ""),
    ("contemplatie.md", ""),
    ("contemplatie.md", "Vorm voor een contemplatie bij één vers"),
    ("contemplatie.md", "Grenzen"),
    ("recitatie.md", "Bij een uitspraakvraag"),
    ("bronnen.md", ""),
}
_VERSREGEL = r"\*\*(?:D1|D2|SD|\d{1,2})(?:–\d{1,2})?\*\*(?: —|$)"  # zonder groep: re.split
_VERS = re.compile(_VERSREGEL, re.M)
_CODE = re.compile(r"\b(?:D1|D2|SD|\d{1,2})\b")


def _rijen(stuk: str) -> tuple[str, list[tuple[str, list[str]]]]:
    """Tabelrijen met verzen in de eerste kolom apart; de rest van het stuk blijft over."""
    rijen = [r for r in stuk.splitlines() if r.startswith("|") and _CODE.search(r.split("|")[1])]
    rest = "\n".join(r for r in stuk.splitlines() if not r.startswith("|"))
    return rest, [(r, _CODE.findall(r.split("|")[1])) for r in rijen]


def stukken(tekst: str, per_rij: bool) -> list[tuple[str, str, list[str]]]:
    """(kopje, tekst, verzen) per vers, per tabelrij of per kopje; lege stukken vallen weg."""
    uit = []
    for sectie in re.split(r"^(?=## )", tekst, flags=re.M):
        kopje = sectie.splitlines()[0][3:] if sectie.startswith("## ") else ""
        for stuk in re.split(f"^(?={_VERSREGEL})", sectie, flags=re.M):
            vers = _VERS.match(stuk)
            delen = [(stuk, _CODE.findall(vers[0]) if vers else [])]
            if per_rij and not vers:
                rest, rijen = _rijen(stuk)
                delen = [(rest, []), *rijen]
            for deel, verzen in delen:
                schoon = "\n".join(r for r in deel.splitlines() if r.strip() != "---").strip()
                if re.sub(r"^#.*$", "", schoon, flags=re.M).strip():
                    uit.append((kopje, schoon, verzen))
    return uit


def lees_skill(skill: Path) -> list[dict]:
    """De stukken van de referentiebestanden, in de vorm van `documenten.lees_document`."""
    documenten = []
    for naam, (soort, licentie, bron, auteur, per_rij) in BESTANDEN.items():
        if not (pad := skill / "references" / naam).exists():
            continue
        tekst = pad.read_text(encoding="utf-8").replace("\r\n", "\n")
        titel = tekst.splitlines()[0].lstrip("# ")
        for nummer, (kopje, stuk, verzen) in enumerate(stukken(tekst, per_rij), start=1):
            if (naam, kopje) in UITGESLOTEN and not verzen:
                continue
            onder = f"vers {', '.join(verzen)}" if verzen else kopje
            kop = {
                "titel": f"{titel} — {onder}" if onder else titel,
                "bron": bron,
                "auteur_traditie": auteur,
                "soort": soort,
                "licentie": licentie,
                "verzen": verzen,
                "themas": [],
                **GOEDKEURING,
            }
            documenten.append(
                {
                    "pad": f"skill/references/{naam}#{nummer}",
                    "kop": kop,
                    "tekst": stuk,
                    "inhoud_hash": hashlib.sha256(f"{kop}{stuk}".encode()).hexdigest(),
                }
            )
    return documenten
