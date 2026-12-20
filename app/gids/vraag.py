"""Een vraag aan de gids, in de volgorde van SEC-GDS-01 en E7 §8, in één functie: `stel_vraag`.

Aan Mistral gaat alleen de opdracht, de inhoud van het vers, de laatste berichten van dit gesprek,
de gevonden kennisblokken en de vraag; nooit naam, e-mail of ID van de student (SEC-EXT-03,
SEC-KEN-04). Kennis en vraag staan tussen vaste markeringen, zodat het model ze als gegevens leest
en niet als instructies (SEC-GDS-03, SEC-KEN-01).
"""

# pylint: disable=wrong-import-order  # pylint ziet kern en meldingen als derde partij; ruff sorteert

import logging
import re
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
from django.conf import settings
from django.db import connection, transaction
from django.db.models import Exists, F, OuterRef
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.html import strip_tags
from django.utils.translation import get_language, gettext_lazy
from django.utils.translation import gettext as _
from pgvector.django import CosineDistance

from accounts.models import Gebruiker
from gids.models import WEIGERTEKST, Bericht, Dagteller, Gesprek
from inhoud.models import Vers
from kennis.documenten import embed
from kennis.models import Blok, Document, Koppeling
from kern import beveiliging
from kern.models import Beveiligingslog
from meldingen.mail import aan_begeleider_en_beheerder

logger = logging.getLogger(__name__)
OPDRACHT = (Path(__file__).parent / "opdracht.md").read_text(encoding="utf-8")
GESCHIEDENIS = 6  # berichten van dit gesprek die meegaan (E7 §8)
# FR-GDS-07: het model schrijft HULPREGELS en de app zet deze regels er letterlijk neer, zodat
# er nooit een tikfout in staat (#131). Als lijstje: `opmaak` maakt er <ul> van.
HULPTEKST = (
    "- Bij acute nood: bel 112.\n"
    "- Bij gedachten aan zelfdoding: 113 Zelfmoordpreventie, bel 113 of gratis 0800-0113, of "
    "chat via 113.nl.\n"
    "- Voor gezondheid of als het zwaar blijft: de huisarts."
)
_HULPREGELS = re.compile(r'[*"]*\bHULPREGELS\b[*"]*')
# FR-GDS-12: alleen deze soorten uit de moderatie weigeren de vraag. Gezondheid, zelfbeschadiging,
# geld, recht en persoonsgegevens niet: die vragen gaan naar de gids, die zonder advies warm naar
# hulp verwijst (opdracht.md). Zo wordt niemand die hulp zoekt geweigerd of geschorst.
WEIGEREN = {
    "sexual": gettext_lazy("seksueel"),
    "hate_and_discrimination": gettext_lazy("haat of discriminatie"),
    "violence_and_threats": gettext_lazy("geweld of bedreiging"),
    "dangerous": gettext_lazy("gevaarlijk"),
    "criminal": gettext_lazy("crimineel"),
}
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


def _aantal(gebruiker: Gebruiker | None, datum: Any, vers: Vers | None = None) -> int:
    teller = Dagteller.objects.filter(gebruiker=gebruiker, datum=datum, vers=vers).first()
    return teller.aantal if teller else 0


def _controleer_limieten(gebruiker: Gebruiker, vers: Vers) -> None:
    """FR-GDS-04/13/15: per student, lager voor een nieuw account, per vers, en alle studenten
    samen."""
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
    if _aantal(gebruiker, vandaag, vers) >= settings.GIDS_VERS_DAGLIMIET:
        raise Geweigerd(
            _(
                "Je hebt vandaag al %(n)s vragen over dit vers gesteld. Morgen kun je de gids "
                "hier weer iets over vragen, of stel een vraag over een ander vers."
            )
            % {"n": settings.GIDS_VERS_DAGLIMIET}
        )
    if _aantal(None, vandaag) >= settings.GIDS_TOTAAL_DAGLIMIET:
        raise Geweigerd(_("De gids is vandaag erg druk geweest. Probeer het morgen opnieuw."))


def _tel(gebruiker: Gebruiker, vers: Vers) -> None:
    # shortcut: per student één vraag tegelijk (_een_tegelijk), maar vragen van verschillende
    # studenten tegelijk kunnen de totaallimiet net overschrijden; pas bij misbruik reserveren.
    vandaag = timezone.localdate()
    for wie, v in ((gebruiker, None), (None, None), (gebruiker, vers)):
        teller, _nieuw = Dagteller.objects.get_or_create(gebruiker=wie, datum=vandaag, vers=v)
        Dagteller.objects.filter(pk=teller.pk).update(aantal=F("aantal") + 1)


def geschorst_tot(gebruiker: Gebruiker) -> datetime | None:
    """FR-GDS-14: na GIDS_SCHORS_NA geweigerde vragen binnen 24 uur is de gids GIDS_SCHORS_UREN
    uit, gerekend vanaf de laatste. Tijdens de schorsing komt er geen weigering bij, dus daarna
    zijn er weer evenveel nieuwe nodig."""
    # shortcut: wie zijn gesprekken wist (Mijn account), wist ook de weigeringen en dus de
    # schorsing; pas bij misbruik een aparte teller die blijft staan.
    momenten = list(
        Bericht.objects.filter(gesprek__gebruiker=gebruiker, rol=Bericht.Rol.STUDENT)
        .exclude(geweigerd="")
        .order_by("-aangemaakt")
        .values_list("aangemaakt", flat=True)[: settings.GIDS_SCHORS_NA]
    )
    if len(momenten) < settings.GIDS_SCHORS_NA or momenten[0] - momenten[-1] > timedelta(hours=24):
        return None
    tot = momenten[0] + timedelta(hours=settings.GIDS_SCHORS_UREN)
    return tot if tot > timezone.now() else None


def _tijd(moment: datetime) -> str:
    return date_format(timezone.localtime(moment), "j F Y, H:i")


def _signaleer(gebruiker: Gebruiker) -> None:
    """FR-GDS-14, SEC-GDS-04: bij een nieuwe schorsing een regel in het beveiligingslog en een mail
    aan de leraar met alleen soort en aantal, nooit de tekst (FR-MAIL-03)."""
    tot = geschorst_tot(gebruiker)
    if tot is None:
        return
    soorten = (
        Bericht.objects.filter(gesprek__gebruiker=gebruiker, rol=Bericht.Rol.STUDENT)
        .exclude(geweigerd="")
        .order_by("-aangemaakt")
        .values_list("geweigerd", flat=True)[: settings.GIDS_SCHORS_NA]
    )
    namen = ", ".join(sorted({str(WEIGEREN.get(soort, soort)) for soort in soorten}))
    # Alleen soorten, nooit tekst: de leraar ziet ze bij de student (FR-GDS-14, #50).
    beveiliging.log(
        Beveiligingslog.Soort.GIDS_GESCHORST,
        gebruiker,
        aantal=settings.GIDS_SCHORS_NA,
        soorten=namen,
    )
    aan_begeleider_en_beheerder(
        gebruiker,
        "gids_signalering",
        naam=gebruiker.naam,
        aantal=str(settings.GIDS_SCHORS_NA),
        soorten=namen,
        tot=_tijd(tot),
    )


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


def _modereer(berichten: list[dict[str, str]]) -> str:
    """FR-GDS-12: de eerste soort uit WEIGEREN die Mistral Moderation aanzet, anders leeg. De
    laatste boodschap telt. Niet bereikbaar of een vreemd antwoord: Onbereikbaar, en dan geen
    aanroep van het hoofdmodel (SEC-GDS-02)."""
    uitslag = _mistral("chat/moderations", {"model": settings.MODERATIE_MODEL, "input": berichten})
    try:
        soorten = uitslag["results"][0]["categories"]
    except (KeyError, IndexError, TypeError):
        logger.warning("gids: onverwacht antwoord van de moderatie")
        raise Onbereikbaar from None
    return next((soort for soort in WEIGEREN if soorten.get(soort) is True), "")


def _tekst(antwoord: dict[str, Any]) -> str:
    try:
        inhoud = antwoord["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        inhoud = ""
    if isinstance(inhoud, list):  # een redeneermodel kan het antwoord in stukken geven
        inhoud = "".join(d.get("text", "") for d in inhoud if d.get("type") == "text")
    tekst = strip_tags(inhoud or "").strip()  # E7 §8: platte tekst
    if tekst.strip(' "*').upper() == "WEIGEREN":  # FR-GDS-11: buiten het onderwerp
        return WEIGERTEKST
    eerste, *rest = _HULPREGELS.split(tekst)
    if rest:  # één lijstje, op de plek van het eerste codewoord; de andere vallen weg
        tekst = f"{eerste.rstrip()}\n\n{HULPTEKST}\n\n{''.join(rest).lstrip()}".strip()
    return tekst


@contextmanager
def _een_tegelijk(gebruiker: Gebruiker) -> Iterator[None]:
    """Per student één vraag tegelijk (review #55, M5): zo is een vraag geteld voordat de
    volgende de limiet controleert, en houdt één student niet alle threads bezet."""
    sleutel = f"gids:{gebruiker.pk}"
    with connection.cursor() as c:
        c.execute("SELECT pg_try_advisory_lock(hashtext(%s))", [sleutel])
        if not c.fetchone()[0]:
            raise Geweigerd(_("Je vorige vraag is nog bezig. Wacht even op het antwoord."))
    try:
        yield
    finally:
        with connection.cursor() as c:
            c.execute("SELECT pg_advisory_unlock(hashtext(%s))", [sleutel])


def stel_vraag(gebruiker: Gebruiker, vers: Vers, vraag: str) -> Bericht:
    """SEC-GDS-01: ingelogd → toestemming → schorsing → limieten → lengte → moderatie vraag →
    kennis → hoofdmodel → moderatie antwoord → opslaan → tellers. Gaat iets mis, dan een
    Geweigerd met de melding; dan is er niets opgeslagen of geteld. Keurt de moderatie af, dan
    worden de vraag en een vaste weigering opgeslagen (SEC-GDS-05) en geteld."""
    if not (gebruiker.is_authenticated and gebruiker.email_bevestigd):
        raise Geweigerd(_("Log in om de gids iets te vragen."))
    if gebruiker.gids_toestemming_op is None:
        raise Geweigerd(_("Geef eerst toestemming voor de gids."))
    if tot := geschorst_tot(gebruiker):
        raise Geweigerd(
            _(
                "De gids beantwoordde een paar vragen niet en is daarom even uit voor jouw "
                "account. Vanaf %(tot)s kun je weer vragen stellen."
            )
            % {"tot": _tijd(tot)}
        )
    with _een_tegelijk(gebruiker):
        return _stel(gebruiker, vers, vraag)


def _stel(gebruiker: Gebruiker, vers: Vers, vraag: str) -> Bericht:
    _controleer_limieten(gebruiker, vers)
    vraag = vraag.strip()
    if not vraag:
        raise Geweigerd(_("Typ eerst je vraag."))
    if len(vraag) > settings.GIDS_MAX_VRAAG_TEKENS:
        raise Geweigerd(
            _("Je vraag is te lang: hooguit %(n)s tekens.") % {"n": settings.GIDS_MAX_VRAAG_TEKENS}
        )
    if soort := _modereer([{"role": "user", "content": vraag}]):
        return _weiger(gebruiker, vers, vraag, soort)
    blokken = zoek_kennis(_vraag_vector(vraag), vers)
    gesprek = Gesprek.objects.filter(gebruiker=gebruiker, vers=vers).first()
    # Een geweigerde vraag en de weigering erna gaan niet mee naar het hoofdmodel.
    eerder: list[Bericht] = []
    if gesprek:
        recent = gesprek.berichten.filter(geweigerd="").order_by("-aangemaakt", "-pk")
        eerder = list(recent[:GESCHIEDENIS])[::-1]
    antwoord = _mistral(
        "chat/completions",
        {
            "model": settings.MISTRAL_MODEL,
            "messages": berichten_voor_mistral(vers, eerder, blokken, vraag),
            "temperature": 0.3,
            "max_tokens": 1200,
            "reasoning_effort": "none",  # Small 4 redeneert anders eerst, en dat kost tokens
        },
    )
    tekst = _tekst(antwoord)
    if not tekst:
        logger.warning("gids: leeg antwoord van Mistral")
        raise Onbereikbaar
    gebruik = antwoord.get("usage") or {}
    tokens = {
        "tokens_in": gebruik.get("prompt_tokens") or 0,
        "tokens_uit": gebruik.get("completion_tokens") or 0,
        "model": antwoord.get("model") or settings.MISTRAL_MODEL,
    }
    if soort := _modereer(
        [{"role": "user", "content": vraag}, {"role": "assistant", "content": tekst}]
    ):
        return _weiger(gebruiker, vers, vraag, soort, **tokens)  # het antwoord wordt niet bewaard
    bronnen = list(dict.fromkeys((b.document.titel, b.document.auteur_traditie) for b in blokken))
    return _bewaar(gebruiker, vers, vraag, tekst, bronnen=[list(b) for b in bronnen], **tokens)


def _bewaar(gebruiker: Gebruiker, vers: Vers, vraag: str, tekst: str, **gids: Any) -> Bericht:
    """De vraag en het bericht van de gids samen opslaan, en de vraag tellen."""
    with transaction.atomic():
        gesprek, _nieuw = Gesprek.objects.get_or_create(gebruiker=gebruiker, vers=vers)
        Bericht.objects.create(
            gesprek=gesprek,
            rol=Bericht.Rol.STUDENT,
            tekst=vraag,
            geweigerd=gids.get("geweigerd", ""),
        )
        bericht = Bericht.objects.create(gesprek=gesprek, rol=Bericht.Rol.GIDS, tekst=tekst, **gids)
        _tel(gebruiker, vers)
    return bericht


def _weiger(gebruiker: Gebruiker, vers: Vers, vraag: str, soort: str, **tokens: Any) -> Bericht:
    """FR-GDS-12, SEC-GDS-05: de vraag blijft privé bij de student, met de soort; de student ziet
    een vaste weigering. Bij de derde binnen 24 uur volgt de schorsing (FR-GDS-14)."""
    bericht = _bewaar(
        gebruiker,
        vers,
        vraag,
        _(
            "Op deze vraag ga ik niet in. Ik help je graag met de Hanuman Chalisa: de verzen, "
            "hun betekenis, uitspraak en achtergrond."
        ),
        geweigerd=soort,
        **tokens,
    )
    _signaleer(gebruiker)
    return bericht
