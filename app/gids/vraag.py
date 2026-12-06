"""Een vraag aan de gids, in de volgorde van SEC-GDS-01 en E7 §8, in één functie: `stel_vraag`.

Aan Mistral gaat alleen de opdracht, de inhoud van het vers, de laatste berichten van dit gesprek,
de gevonden kennisblokken en de vraag; nooit naam, e-mail of ID van de student (SEC-EXT-03,
SEC-KEN-04). Kennis en vraag staan tussen vaste markeringen, zodat het model ze als gegevens leest
en niet als instructies (SEC-GDS-03, SEC-KEN-01).
"""

import logging
import re
from datetime import timedelta
from pathlib import Path
from typing import Any

import httpx
from django.conf import settings
from django.db import transaction
from django.db.models import Exists, F, OuterRef
from django.utils import timezone
from django.utils.html import strip_tags
from django.utils.translation import get_language
from django.utils.translation import gettext as _
from pgvector.django import CosineDistance

from accounts.models import Gebruiker
from gids.models import Bericht, Dagteller, Gesprek
from inhoud.models import Vers
from kennis.documenten import embed
from kennis.models import Blok, Document, Koppeling

logger = logging.getLogger(__name__)
OPDRACHT = (Path(__file__).parent / "opdracht.md").read_text(encoding="utf-8")
GESCHIEDENIS = 6  # berichten van dit gesprek die meegaan (E7 §8)
_MARKERING = re.compile(r"</?\s*(vers|laag|bronmateriaal|vraag_van_student)\b[^>]*>", re.I)


class Geweigerd(Exception):  # noqa: N818  # Nederlandse naam, zoals de rest van de code
    """De vraag gaat niet door; de tekst is de melding voor de student."""


class Onbereikbaar(Geweigerd):
    """Mistral is niet bereikbaar, of er is geen sleutel (FR-GDS-09). Er wordt niets geteld."""

    def __init__(self) -> None:
        super().__init__(_("De gids is nu niet beschikbaar. Probeer het later opnieuw."))


def _schoon(tekst: str) -> str:
    """Geen eigen markering in tekst van buiten: zo kan niets uit zijn gemarkeerde blok breken."""
    return _MARKERING.sub("", tekst)


def _aantal(gebruiker: Gebruiker | None, datum: Any) -> int:
    teller = Dagteller.objects.filter(gebruiker=gebruiker, datum=datum).first()
    return teller.aantal if teller else 0


def _controleer_limieten(gebruiker: Gebruiker) -> None:
    """FR-GDS-04/13: per student, lager voor een nieuw account, en alle studenten samen."""
    vandaag = timezone.localdate()
    nieuw = gebruiker.aangemaakt > timezone.now() - timedelta(days=settings.GIDS_NIEUW_DAGEN)
    limiet = settings.GIDS_DAGLIMIET
    if nieuw:
        limiet = min(limiet, settings.GIDS_NIEUW_DAGLIMIET)
    if _aantal(gebruiker, vandaag) >= limiet:
        raise Geweigerd(
            _("Je hebt vandaag al %(n)s vragen gesteld. Morgen kun je de gids weer iets vragen.")
            % {"n": limiet}
        )
    if _aantal(None, vandaag) >= settings.GIDS_TOTAAL_DAGLIMIET:
        raise Geweigerd(_("De gids is vandaag erg druk geweest. Probeer het morgen opnieuw."))


def _tel(gebruiker: Gebruiker) -> None:
    # shortcut: twee gelijktijdige vragen kunnen samen net over de limiet gaan; pas bij misbruik
    # een vergrendeling (select_for_update) vóór de aanroep.
    vandaag = timezone.localdate()
    for wie in (gebruiker, None):
        teller, _nieuw = Dagteller.objects.get_or_create(gebruiker=wie, datum=vandaag)
        Dagteller.objects.filter(pk=teller.pk).update(aantal=F("aantal") + 1)


def zoek_kennis(vector: list[float], vers: Vers) -> list[Blok]:
    """FR-KEN-04: de best passende blokken uit goedgekeurde documenten (cosine), met de blokken
    die bij dit vers horen eerst."""
    # shortcut: blokken van dit vers gaan altijd voor; de skill geeft hooguit 4 per vers, dus er
    # blijft plaats voor andere. Komen er per vers meer dan KENNIS_TOP_N, dan een plafond per vers.
    bij_vers = Koppeling.objects.filter(
        blok=OuterRef("pk"), soort=Koppeling.Soort.VERS, waarde=vers.code
    )
    return list(
        Blok.objects.filter(document__status=Document.Status.GOEDGEKEURD)
        .select_related("document")
        .annotate(bij_vers=Exists(bij_vers), afstand=CosineDistance("embedding", vector))
        .order_by("-bij_vers", "afstand")[: settings.KENNIS_TOP_N]
    )


def _versinhoud(vers: Vers) -> str:
    lagen = "\n".join(
        f'<laag soort="{laag.get_soort_display()}">\n{_schoon(laag.tekst)}\n</laag>'
        for laag in vers.lagen.filter(taal=get_language())
    )
    return (
        f'<vers naam="{vers.naam}">\n'
        f"Devanagari: {_schoon(vers.devanagari)}\n"
        f"Transliteratie: {_schoon(vers.transliteratie)}\n"
        f"Vertaling: {_schoon(vers.vertaling)}\n{lagen}\n</vers>"
    )


def _bronmateriaal(blok: Blok) -> str:
    titel = _schoon(blok.document.titel).replace('"', "'")
    auteur = _schoon(blok.document.auteur_traditie).replace('"', "'")
    return (
        f'<bronmateriaal titel="{titel}" auteur="{auteur}">\n{_schoon(blok.tekst)}\n'
        "</bronmateriaal>"
    )


def _als_vraag(tekst: str) -> str:
    return f"<vraag_van_student>\n{_schoon(tekst)}\n</vraag_van_student>"


def berichten_voor_mistral(
    vers: Vers, eerder: list[Bericht], blokken: list[Blok], vraag: str
) -> list[dict[str, str]]:
    """E7 §8: opdracht, vers en bronmateriaal; dan de laatste berichten; dan de nieuwe vraag."""
    systeem = "\n\n".join([OPDRACHT, _versinhoud(vers), *map(_bronmateriaal, blokken)])
    return [
        {"role": "system", "content": systeem},
        *(
            {"role": "user", "content": _als_vraag(b.tekst)}
            if b.rol == Bericht.Rol.STUDENT
            else {"role": "assistant", "content": b.tekst}
            for b in eerder
        ),
        {"role": "user", "content": _als_vraag(vraag)},
    ]


def _mistral(pad: str, gegevens: dict[str, Any]) -> dict[str, Any]:
    """Eén aanroep over https met time-out; één nieuwe poging bij een netwerkfout (E7 §8). De
    sleutel komt nooit in een melding of het logboek (SEC-EXT-02)."""
    if not settings.MISTRAL_API_KEY:
        logger.warning("gids: geen MISTRAL_API_KEY")
        raise Onbereikbaar
    for poging in (1, 2):
        try:
            antwoord = httpx.post(
                f"{settings.MISTRAL_BASE_URL}/{pad}",
                headers={"Authorization": f"Bearer {settings.MISTRAL_API_KEY}"},
                json=gegevens,
                timeout=settings.GIDS_TIMEOUT_SECONDEN,
            )
        except httpx.TransportError as fout:
            logger.warning(
                "gids: Mistral niet bereikbaar (%s, poging %s)", type(fout).__name__, poging
            )
            continue
        if antwoord.is_success:
            return antwoord.json()
        logger.warning("gids: Mistral gaf status %s", antwoord.status_code)
        break
    raise Onbereikbaar


def _vraag_vector(vraag: str) -> list[float]:
    """De vraag als vector via Mistral Embed (kennis.documenten); alleen de vraagtekst gaat mee."""
    if not settings.MISTRAL_API_KEY:
        logger.warning("gids: geen MISTRAL_API_KEY")
        raise Onbereikbaar
    for poging in (1, 2):
        try:
            return embed([vraag], timeout=settings.GIDS_TIMEOUT_SECONDEN)[0]
        except httpx.TransportError as fout:
            logger.warning(
                "gids: Mistral Embed niet bereikbaar (%s, poging %s)", type(fout).__name__, poging
            )
        except httpx.HTTPStatusError as fout:
            logger.warning("gids: Mistral Embed gaf status %s", fout.response.status_code)
            break
    raise Onbereikbaar


def _tekst(antwoord: dict[str, Any]) -> str:
    try:
        inhoud = antwoord["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        inhoud = ""
    if isinstance(inhoud, list):  # een redeneermodel kan het antwoord in stukken geven
        inhoud = "".join(d.get("text", "") for d in inhoud if d.get("type") == "text")
    return strip_tags(inhoud or "").strip()  # E7 §8: platte tekst


def stel_vraag(gebruiker: Gebruiker, vers: Vers, vraag: str) -> Bericht:
    """SEC-GDS-01: ingelogd → toestemming → limieten → lengte → kennis → hoofdmodel → opslaan →
    tellers. De moderatie (#46) komt vóór en na het hoofdmodel. Gaat iets mis, dan een
    Geweigerd met de melding; dan is er niets opgeslagen of geteld."""
    if not (gebruiker.is_authenticated and gebruiker.email_bevestigd):
        raise Geweigerd(_("Log in om de gids iets te vragen."))
    if gebruiker.gids_toestemming_op is None:
        raise Geweigerd(_("Geef eerst toestemming voor de gids."))
    _controleer_limieten(gebruiker)
    vraag = vraag.strip()
    if not vraag:
        raise Geweigerd(_("Typ eerst je vraag."))
    if len(vraag) > settings.GIDS_MAX_VRAAG_TEKENS:
        raise Geweigerd(
            _("Je vraag is te lang: hooguit %(n)s tekens.") % {"n": settings.GIDS_MAX_VRAAG_TEKENS}
        )
    blokken = zoek_kennis(_vraag_vector(vraag), vers)
    gesprek = Gesprek.objects.filter(gebruiker=gebruiker, vers=vers).first()
    eerder = (
        list(gesprek.berichten.order_by("-aangemaakt", "-pk")[:GESCHIEDENIS])[::-1]
        if gesprek
        else []
    )
    antwoord = _mistral(
        "chat/completions",
        {
            "model": settings.MISTRAL_MODEL,
            "messages": berichten_voor_mistral(vers, eerder, blokken, vraag),
            "temperature": 0.3,
            "max_tokens": 600,
            "reasoning_effort": "none",  # Small 4 redeneert anders eerst, en dat kost tokens
        },
    )
    tekst = _tekst(antwoord)
    if not tekst:
        logger.warning("gids: leeg antwoord van Mistral")
        raise Onbereikbaar
    gebruik = antwoord.get("usage") or {}
    bronnen = list(dict.fromkeys((b.document.titel, b.document.auteur_traditie) for b in blokken))
    with transaction.atomic():
        gesprek, _nieuw = Gesprek.objects.get_or_create(gebruiker=gebruiker, vers=vers)
        Bericht.objects.create(gesprek=gesprek, rol=Bericht.Rol.STUDENT, tekst=vraag)
        bericht = Bericht.objects.create(
            gesprek=gesprek,
            rol=Bericht.Rol.GIDS,
            tekst=tekst,
            tokens_in=gebruik.get("prompt_tokens") or 0,
            tokens_uit=gebruik.get("completion_tokens") or 0,
            model=antwoord.get("model") or settings.MISTRAL_MODEL,
            bronnen=[list(b) for b in bronnen],
        )
        _tel(gebruiker)
    return bericht
