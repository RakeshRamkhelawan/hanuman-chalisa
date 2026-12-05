import base64

import pytest

# Elke pagina telt mee in de snelheidslimiet, en die staat in de databasecache.
pytestmark = pytest.mark.django_db


def basic(wachtwoord: str) -> str:
    return "Basic " + base64.b64encode(f"loes:{wachtwoord}".encode()).decode()


@pytest.fixture
def met_wachtwoord(settings):
    settings.TESTOMGEVING_WACHTWOORD = "verzonnen-testwachtwoord"


def test_zonder_wachtwoord_vraagt_de_browser_erom(client, met_wachtwoord):
    antwoord = client.get("/voorbeeld")
    assert antwoord.status_code == 401
    assert antwoord["WWW-Authenticate"].startswith('Basic realm="Testomgeving"')
    assert "Content-Security-Policy" in antwoord
    assert antwoord["X-Frame-Options"] == "DENY"


@pytest.mark.parametrize("kop", [basic("fout"), "Basic !!geen-base64!!", "Bearer x", basic("")])
def test_verkeerd_wachtwoord_geeft_401(client, met_wachtwoord, kop):
    assert client.get("/voorbeeld", HTTP_AUTHORIZATION=kop).status_code == 401


def test_goed_wachtwoord_geeft_de_pagina(client, met_wachtwoord):
    kop = basic("verzonnen-testwachtwoord")
    assert client.get("/voorbeeld", HTTP_AUTHORIZATION=kop).status_code == 200


@pytest.mark.eis("FR-OPN-04")
def test_gezondheidscheck_blijft_open_voor_de_bewaking(client, met_wachtwoord):
    assert client.get("/gezond").status_code == 200


def test_zonder_instelling_geen_wachtwoord_zoals_op_productie(client, settings):
    settings.TESTOMGEVING_WACHTWOORD = ""
    assert client.get("/voorbeeld").status_code == 200
