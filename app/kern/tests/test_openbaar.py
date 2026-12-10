"""Welkomscherm en openbare pagina's (FR-OPN-01/02/03)."""

import pytest
from django.urls import reverse

from accounts.tests.test_inloggen import inloggen, maak

# Elke pagina telt mee in de snelheidslimiet, en die telt in de database.
pytestmark = pytest.mark.django_db

OPENBAAR = ["/", "/privacy/", "/voorwaarden/", "/toegankelijkheid/"]


@pytest.mark.eis("FR-OPN-01")
def test_welkomscherm_met_aanmelden_en_inloggen(client):
    antwoord = client.get("/")
    assert antwoord.status_code == 200
    html = antwoord.content.decode()
    assert f'class="knop knop--primair" href="{reverse("aanmelden")}"' in html
    assert f'class="knop knop--secundair" href="{reverse("inloggen")}"' in html
    assert 'lang="hi"' in html


@pytest.mark.eis("FR-OPN-01")
def test_ingelogd_door_naar_pad(client):
    maak()
    inloggen(client)
    antwoord = client.get("/")
    assert antwoord.status_code == 302
    assert antwoord["Location"] == reverse("pad")


@pytest.mark.eis("FR-OPN-02")
@pytest.mark.parametrize("adres", OPENBAAR[1:])
def test_openbare_pagina_zonder_inloggen_en_als_concept(client, settings, adres):
    settings.PRIVACY_VERSIE = "concept"
    antwoord = client.get(adres)
    assert antwoord.status_code == 200
    assert "Concept." in antwoord.content.decode()


@pytest.mark.eis("FR-OPN-02")
@pytest.mark.parametrize("adres", OPENBAAR[1:])
def test_goedgekeurde_tekst_zonder_concept_met_versie_en_naam(client, settings, adres):
    settings.PRIVACY_VERSIE = "2026-12-20"
    settings.VERANTWOORDELIJKE = "Loes Voorbeeld"
    html = client.get(adres).content.decode()
    assert "Concept." not in html and "Versie: 2026-12-20" in html
    if adres != "/toegankelijkheid/":
        assert "Loes Voorbeeld" in html


@pytest.mark.eis("FR-OPN-02")
def test_teksten_zijn_goedgekeurd(client):
    """#52: Loes keurde de teksten goed; de app draait niet meer met de conceptversie."""
    assert "Concept." not in client.get("/privacy/").content.decode()


@pytest.mark.eis("FR-OPN-02")
@pytest.mark.parametrize("adres", [*OPENBAAR, "/inloggen/", "/aanmelden/", "/voorbeeld"])
def test_voettekst_linkt_naar_de_drie_paginas(client, adres):
    html = client.get(adres).content.decode()
    for naam in ("privacy", "voorwaarden", "toegankelijkheid"):
        assert f'href="{reverse(naam)}"' in html


@pytest.mark.eis("FR-OPN-03")
@pytest.mark.parametrize("waarde", ["", "http://doneer.voorbeeld.test", "javascript:alert(1)"])
def test_geen_donatielink_zonder_https_adres(client, settings, waarde):
    settings.DONATIE_URL = waarde
    for adres in OPENBAAR:
        assert "Doneren" not in client.get(adres).content.decode()


@pytest.mark.eis("FR-OPN-03")
def test_donatielink_met_https_adres(client, settings):
    settings.DONATIE_URL = "https://doneer.voorbeeld.test/loes"
    link = '<a href="https://doneer.voorbeeld.test/loes" rel="noopener noreferrer">Doneren</a>'
    for adres in OPENBAAR:
        assert link in client.get(adres).content.decode()
