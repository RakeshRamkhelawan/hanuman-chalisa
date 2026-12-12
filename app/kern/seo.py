"""Centrale registratie voor SEO en AI-vindbaarheid (E9, ADR 0042).

Een openbare view (`kern.rechten.openbaar`) is niet vanzelf een pagina voor een zoekmachine of
een AI-gids: een eenmalige aanmeldlink of de gezondheidscheck is ook openbaar, maar niets om te
indexeren of te citeren. Deze module houdt op één plek bij welke openbare route in
`robots.txt`, `/llms.txt` en `/sitemap.xml` thuishoort en welke bewust niet, en welke
voorvoegsels het besloten leerpad afschermen. `kern/tests/test_seo.py` toetst deze indeling
tegen de echte URLconf, zodat een nieuwe route niet onopgemerkt blijft.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Pagina:
    """Eén publieke, indexeerbare pagina."""

    naam: str  # url-name (reverse())
    beschrijving: str  # meta-description, ook gebruikt in /llms.txt
    faq: tuple[tuple[str, str], ...] = field(default_factory=tuple)  # (vraag, antwoord)


# VND-TEC-02/03/04/06: de volledige lijst publieke pagina's. Een nieuwe publieke pagina komt
# hier bij; sitemap.xml, /llms.txt en de meta-description/canonical volgen daar vanzelf uit.
PUBLIEKE_PAGINAS: tuple[Pagina, ...] = (
    Pagina(
        naam="welkom",
        beschrijving=(
            "Leer de Hanuman Chalisa vers voor vers: klank, woord, verhaal en stilte, "
            "met een leraar die meekijkt."
        ),
    ),
    Pagina(
        naam="aanmelden",
        beschrijving=(
            "Maak een gratis account aan op hanumanchalisa.nl en begin je eigen pad "
            "door de 43 verzen van de Hanuman Chalisa."
        ),
    ),
    Pagina(
        naam="privacy",
        beschrijving=(
            "De privacyverklaring van hanumanchalisa.nl: welke gegevens we bewaren, "
            "waarom, en wat je zelf kunt doen."
        ),
    ),
    Pagina(
        naam="voorwaarden",
        beschrijving=(
            "De voorwaarden voor het gebruik van hanumanchalisa.nl, met de regels voor de AI-gids."
        ),
    ),
    Pagina(
        naam="toegankelijkheid",
        beschrijving=(
            "De toegankelijkheidsverklaring van hanumanchalisa.nl: ons doel, wat er "
            "al goed werkt en wat nog niet."
        ),
    ),
)

# Openbare routes die bewust buiten sitemap/llms.txt/JSON-LD blijven: geen zelfstandige inhoud
# om te indexeren of te citeren. Vorm van de reden telt niet; de test hieronder toetst alleen
# dat elke openbare route hier óf in PUBLIEKE_PAGINAS is ingedeeld.
NIET_INDEXEREN: dict[str, str] = {
    "aanmelden_verstuurd": "tussenscherm na een actie, geen zelfstandige inhoud",
    "bevestig_opnieuw": "actieformulier, geen inhoud",
    "bevestig": "adres bevat een eenmalig token",
    "wachtwoord_vergeten": "actieformulier, geen inhoud",
    "wachtwoord_nieuw": "adres bevat een eenmalig token",
    "uitnodiging": "adres bevat een eenmalig, persoonlijk token",
    "inloggen": "actieformulier, geen zelfstandige inhoud",
    "inloggen_code": "actiescherm binnen het inlogproces",
    "uitloggen": "actie, geen inhoud",
    "email_bevestig": "adres bevat een eenmalig token (ligt ook al achter Disallow: /account/)",
    "gezond": "gezondheidscheck (platte tekst), geen pagina",
    "voorbeeld": "alleen lokaal of op test (settings.VOORBEELD), nooit op productie",
    "robots_txt": "infrastructuurbestand, geen inhoudspagina",
    "llms_txt": "infrastructuurbestand, geen inhoudspagina (en verwijst zelf al naar de pagina's)",
    "sitemap_xml": "infrastructuurbestand, geen inhoudspagina",
}

# VND-TEC-01, ADR 0042: voorvoegsels van het besloten leerpad, accounts en de leraarsomgeving.
# Let op: dit zijn de echte URL-voorvoegsels uit `config/urls.py` e.a. (bijv. "pad/", niet
# "leerpad/" — dat pad bestaat niet; de Django-app heet wel `leerpad`). De secret beheerpad
# (`settings.BEHEER_PAD`) staat hier bewust niet bij: die in `robots.txt` noemen zou het bestaan
# en adres van het beheerscherm juist verklappen aan elke crawler die het bestand leest.
BESLOTEN_VOORVOEGSELS: tuple[str, ...] = (
    "pad/",
    "vers/",
    "oefenen/",
    "woordenlijst/",
    "reciteren/",
    "account/",
    "reflecties/",
    "berichten/",
    "leraar/",
    "feedback/",
)


def pagina_voor(url_naam: str | None) -> Pagina | None:
    """De publieke pagina voor deze url-name, of None (ook voor een besloten of onbekende naam)."""
    return next((p for p in PUBLIEKE_PAGINAS if p.naam == url_naam), None)
