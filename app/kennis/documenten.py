"""Kennisdocumenten lezen, controleren, knippen en inbedden (FR-KEN-01/03/08, P18)."""

import hashlib
import math
import re
import time
from datetime import date
from pathlib import Path

import httpx
import yaml
from django.conf import settings

from kennis.models import Document

KENNIS = Path(settings.BASE_DIR).parent / "kennis"  # in het image: /kennis
VERPLICHT = [  # FR-KEN-01
    "titel",
    "bron",
    "auteur_traditie",
    "soort",
    "licentie",
    "verzen",
    "themas",
    "status",
    "goedgekeurd_door",
    "goedgekeurd_op",
]
LIJSTEN = ["verzen", "personen", "episodes", "themas"]
_KOP = re.compile(r"\A---\n(.*?)\n---\n(.*)\Z", re.S)


def controleer_kop(kop: dict) -> None:
    """FR-KEN-01/08: alle velden, toegestane licentie en status, bij goedkeuring wie en wanneer."""
    if ontbreekt := [veld for veld in VERPLICHT if veld not in kop]:
        raise ValueError("ontbreekt in de kop: " + ", ".join(ontbreekt))
    if leeg := [v for v in ["titel", "bron", "auteur_traditie", "soort"] if not kop[v]]:
        raise ValueError("leeg in de kop: " + ", ".join(leeg))
    if kop["licentie"] not in Document.Licentie.values:
        raise ValueError(f"licentie '{kop['licentie']}' is niet toegestaan (FR-KEN-08)")
    if kop["status"] not in Document.Status.values:
        raise ValueError(f"onbekende status '{kop['status']}'")
    if geen_lijst := [v for v in LIJSTEN if not isinstance(kop.get(v) or [], list)]:
        raise ValueError("geen lijst: " + ", ".join(geen_lijst))
    goedgekeurd = kop["status"] == Document.Status.GOEDGEKEURD
    if goedgekeurd and not (kop["goedgekeurd_door"] and isinstance(kop["goedgekeurd_op"], date)):
        raise ValueError("goedgekeurd, maar zonder goedgekeurd_door en een datum in goedgekeurd_op")


def lees_document(pad: Path, map: Path) -> dict:  # noqa: A002
    """Kop en tekst van één document. Klopt de kop niet, dan een ValueError met de reden."""
    ruw = pad.read_text(encoding="utf-8").replace("\r\n", "\n")
    if not (delen := _KOP.match(ruw)):
        raise ValueError("geen kop tussen twee regels '---'")
    try:
        kop = yaml.safe_load(delen[1])
    except yaml.YAMLError as fout:
        raise ValueError(f"de kop is geen geldige YAML ({fout})") from fout
    if not isinstance(kop, dict):
        raise ValueError("de kop bevat geen velden")
    controleer_kop(kop)
    if not (tekst := delen[2].strip()):
        raise ValueError("geen tekst onder de kop")
    return {
        "pad": pad.relative_to(map).as_posix(),
        "kop": kop,
        "tekst": tekst,
        "inhoud_hash": hashlib.sha256(ruw.encode()).hexdigest(),
    }


def schat_tokens(tekst: str) -> int:
    # shortcut: 4 tokens per 3 woorden; een echte tokenizer pas als blokken te lang blijken.
    return math.ceil(len(tekst.split()) * 4 / 3)


def knip(tekst: str) -> list[str]:
    """Blokken van KENNIS_BLOK_TOKENS met KENNIS_OVERLAP_TOKENS overlap (geschat in woorden)."""
    woorden = re.findall(r"\S+\s*", tekst)
    lengte = settings.KENNIS_BLOK_TOKENS * 3 // 4
    stap = (settings.KENNIS_BLOK_TOKENS - settings.KENNIS_OVERLAP_TOKENS) * 3 // 4
    eind = max(len(woorden) - (lengte - stap), 1)
    return ["".join(woorden[i : i + lengte]).strip() for i in range(0, eind, stap)]


def embed(teksten: list[str], timeout: float = 60) -> list[list[float]]:
    """Vectoren van Mistral Embed. Alleen documenttekst of de vraag gaat naar Mistral
    (SEC-KEN-04)."""
    if not settings.MISTRAL_API_KEY:
        raise ValueError("MISTRAL_API_KEY ontbreekt in .env (P08)")
    for wacht in [1, 2, 4, 0]:  # bij 429 (te veel aanvragen) even wachten en opnieuw
        antwoord = httpx.post(
            f"{settings.MISTRAL_BASE_URL}/embeddings",
            headers={"Authorization": f"Bearer {settings.MISTRAL_API_KEY}"},
            json={"model": settings.EMBED_MODEL, "input": teksten},
            timeout=timeout,
        )
        if antwoord.status_code != httpx.codes.TOO_MANY_REQUESTS or not wacht:
            break
        time.sleep(wacht)
    antwoord.raise_for_status()
    return [d["embedding"] for d in sorted(antwoord.json()["data"], key=lambda d: d["index"])]
