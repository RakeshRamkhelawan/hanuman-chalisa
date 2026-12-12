"""SEO en AI-vindbaarheid (E9, ADR 0042, issue #194): robots.txt, /llms.txt, /sitemap.xml en de
meta-gegevens/structured data op elke publieke pagina."""

import json
import re

import pytest
from django.urls import URLResolver, get_resolver, reverse

from kern import seo
from kern.tests.scenario import schone_limieten
from kern.tests.test_geen_naam import NAAM

__all__ = ["schone_limieten"]  # fixture uit scenario.py (autouse)

pytestmark = pytest.mark.django_db


def _openbare_url_namen() -> set[str]:
    """Elke naam uit de echte URLconf waarvan de view de regel "openbaar" draagt
    (`kern.rechten.openbaar`) — rechtstreeks uit de URLconf, niet uit deze lijst zelf, zodat een
    nieuwe `@openbaar`-view niet onopgemerkt blijft."""

    def _wandel(resolver) -> set[str]:
        namen: set[str] = set()
        for patroon in resolver.url_patterns:
            if isinstance(patroon, URLResolver):
                namen |= _wandel(patroon)
            elif getattr(patroon.callback, "regel", None) == "openbaar" and patroon.name:
                namen.add(patroon.name)
        return namen

    return _wandel(get_resolver())


def _niet_openbare_voorvoegsels() -> set[str]:
    """Het eerste padsegment van elke route waarvan alle patronen met dat voorvoegsel niet
    indexeerbaar zijn — een niet-openbare regel (`ingelogd`/`leraar`), of openbaar maar met een
    reden uitgesloten (`seo.NIET_INDEXEREN`, zoals een token-adres) — om
    `seo.BESLOTEN_VOORVOEGSELS` tegen de echte URLconf te toetsen. Het geheime beheerpad
    (`settings.BEHEER_PAD`) telt bewust niet mee: dat hoort nooit in `robots.txt` te staan."""
    prive = "ingelogd", "leraar"
    token = "_token_of_actie"  # openbaar, maar al uitgesloten in seo.NIET_INDEXEREN

    def _wandel(resolver, voorvoegsel_tot_nu: str = "") -> list[tuple[str, str | None]]:
        resultaat: list[tuple[str, str | None]] = []
        for patroon in resolver.url_patterns:
            volledig = voorvoegsel_tot_nu + str(patroon.pattern)
            if isinstance(patroon, URLResolver):
                resultaat += _wandel(patroon, volledig)
                continue
            regel = getattr(patroon.callback, "regel", None)
            if regel == "openbaar" and patroon.name in seo.NIET_INDEXEREN:
                regel = token
            resultaat.append((volledig, regel))
        return resultaat

    per_voorvoegsel: dict[str, set[str | None]] = {}
    for volledig, regel in _wandel(get_resolver()):
        if "/" not in volledig:
            continue  # los adres zonder voorvoegsel (gezond, llms.txt, …), geen groep
        eerste = volledig.split("/", 1)[0] + "/"
        per_voorvoegsel.setdefault(eerste, set()).add(regel)
    return {
        voorvoegsel
        for voorvoegsel, regels in per_voorvoegsel.items()
        if regels <= {*prive, token} and regels & set(prive)
    }


@pytest.mark.eis("VND-TEC-01", "VND-TEC-03")
def test_elke_openbare_route_is_ingedeeld():
    """Elke route met de regel "openbaar" staat óf in de sitemap/llms.txt (`PUBLIEKE_PAGINAS`),
    óf is bewust uitgesloten met een reden (`NIET_INDEXEREN`) — nooit allebei, nooit geen van
    beide. Zo blijft een nieuwe `@openbaar`-view niet onopgemerkt buiten beeld."""
    publiek = {p.naam for p in seo.PUBLIEKE_PAGINAS}
    uitgesloten = set(seo.NIET_INDEXEREN)
    assert publiek & uitgesloten == set()
    assert publiek | uitgesloten == _openbare_url_namen()


@pytest.mark.eis("VND-TEC-01")
def test_besloten_voorvoegsels_dekken_precies_de_niet_openbare_routes():
    assert set(seo.BESLOTEN_VOORVOEGSELS) == _niet_openbare_voorvoegsels()


@pytest.mark.eis("VND-TEC-01")
def test_robots_txt_staat_publieke_paginas_toe_en_sluit_besloten_paden_af(client):
    tekst = client.get("/robots.txt").content.decode()
    assert tekst.splitlines()[0] == "User-agent: *"
    assert "Allow: /" in tekst
    for voorvoegsel in seo.BESLOTEN_VOORVOEGSELS:
        assert f"Disallow: /{voorvoegsel}" in tekst
    assert "Sitemap: " in tekst and "/sitemap.xml" in tekst
    # Geen enkele crawler wordt apart genoemd of geweigerd (ADR 0042, besluit 3).
    assert "gptbot" not in tekst.lower()
    assert "claudebot" not in tekst.lower()


@pytest.mark.eis("VND-TEC-01")
def test_robots_txt_verklapt_het_geheime_beheerpad_niet(client, settings):
    settings.BEHEER_PAD = "geheim-beheerpad-xyz"
    tekst = client.get("/robots.txt").content.decode()
    assert "geheim-beheerpad-xyz" not in tekst


@pytest.mark.eis("VND-TEC-02")
def test_llms_txt_bestaat_is_markdown_en_bevat_geen_besloten_pad(client):
    antwoord = client.get("/llms.txt")
    assert antwoord.status_code == 200
    assert antwoord["Content-Type"].startswith("text/markdown")
    tekst = antwoord.content.decode()
    assert tekst.startswith("# hanumanchalisa.nl")
    for naam in [p.naam for p in seo.PUBLIEKE_PAGINAS]:
        assert reverse(naam) in tekst
    for voorvoegsel in seo.BESLOTEN_VOORVOEGSELS:
        assert f"/{voorvoegsel}" not in tekst


@pytest.mark.eis("VND-TEC-03")
def test_sitemap_bevat_precies_de_publieke_paginas(client):
    antwoord = client.get("/sitemap.xml")
    assert antwoord["Content-Type"].startswith("application/xml")
    tekst = antwoord.content.decode()
    assert tekst.count("<url>") == len(seo.PUBLIEKE_PAGINAS)
    for pagina in seo.PUBLIEKE_PAGINAS:
        assert f"<loc>http://testserver{reverse(pagina.naam)}</loc>" in tekst
    for voorvoegsel in seo.BESLOTEN_VOORVOEGSELS:
        assert f"/{voorvoegsel}" not in tekst


@pytest.mark.eis("VND-TEC-06", "VND-TEC-07")
def test_elke_publieke_pagina_heeft_unieke_titel_beschrijving_en_canonical(client):
    titels, beschrijvingen, canonicals = set(), set(), set()
    for pagina in seo.PUBLIEKE_PAGINAS:
        inhoud = client.get(reverse(pagina.naam)).content.decode()
        assert re.search(r'<html lang="nl"', inhoud)
        titel = re.search(r"<title>(.*?)</title>", inhoud, re.DOTALL)
        beschrijving = re.search(r'<meta name="description" content="([^"]*)"', inhoud)
        canonical = re.search(r'<link rel="canonical" href="([^"]*)"', inhoud)
        assert titel and beschrijving and canonical
        titels.add(re.sub(r"\s+", " ", titel.group(1)).strip())
        beschrijvingen.add(beschrijving.group(1))
        canonicals.add(canonical.group(1))
        assert canonical.group(1) == f"http://testserver{reverse(pagina.naam)}"
    assert len(titels) == len(beschrijvingen) == len(canonicals) == len(seo.PUBLIEKE_PAGINAS)


@pytest.mark.eis("VND-TEC-04")
def test_json_ld_organization_website_zonder_persoonsnaam(client):
    for pagina in seo.PUBLIEKE_PAGINAS:
        inhoud = client.get(reverse(pagina.naam)).content.decode()
        blok = re.search(r'<script type="application/ld\+json">(.*?)</script>', inhoud, re.DOTALL)
        assert blok, f"geen JSON-LD op {pagina.naam}"
        data = json.loads(blok.group(1))
        assert data["@context"] == "https://schema.org"
        types = {knoop["@type"] for knoop in data["@graph"]}
        assert {"Organization", "WebSite"} <= types
        for knoop in data["@graph"]:
            if knoop["@type"] in ("Organization", "WebSite"):
                assert knoop["name"] == "hanumanchalisa.nl"
        assert not NAAM.search(blok.group(1))


@pytest.mark.eis("VND-TEC-10")
def test_json_ld_schrijft_geen_csp_meldingen_toe(client):
    """VND-TEC-10: statisch en zelf gehost; het JSON-LD-blok heeft geen `src=` en is geen
    uitvoerbaar script voor de browser (`type="application/ld+json"`), dus de CSP-test (E4,
    `kern/tests/test_beveiliging.py::test_csp_alleen_eigen_site_zonder_inline`) blijft ongemoeid."""
    inhoud = client.get(reverse("welkom")).content.decode()
    assert 'type="application/ld+json"' in inhoud
    assert "<script src=" not in inhoud.replace(' type="application/ld+json"', "")


def test_generieke_foutpagina_zonder_verzoek_in_de_context_crasht_niet(settings, rf):
    """Regressie: de generieke 500-pagina van Django rendert `basis.html` met een kale Context
    zonder "request" (bewust, zodat een stuk verzoek de foutpagina niet laat crashen). De eerste
    versie van `{% seo_meta %}`/`{% seo_json_ld %}` ging daar met een KeyError onderuit."""
    settings.DEBUG = False
    from django.template import loader

    loader.render_to_string("500.html")


@pytest.mark.eis("VND-TEC-05")
def test_geen_paginas_met_ongedekte_faq_schema():
    """VND-TEC-05: alleen FAQPage-schema waar de inhoud al in vraag-antwoordvorm staat. Geen van
    de huidige publieke pagina's is zo geschreven (zie het testverslag); `Pagina.faq` activeert
    FAQPage-schema vanzelf zodra dat wel zo is (handmatige controle blijft nodig, P04)."""
    assert all(pagina.faq == () for pagina in seo.PUBLIEKE_PAGINAS)
