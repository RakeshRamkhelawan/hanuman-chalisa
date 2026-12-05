import logging

import pytest

pytestmark = pytest.mark.django_db


@pytest.mark.eis("NFR-BES-05")
def test_onderhoudsmodus_toont_nette_melding(client, settings):
    settings.ONDERHOUDSMODUS = True
    antwoord = client.get("/voorbeeld")
    assert antwoord.status_code == 503
    assert antwoord["Retry-After"] == "600"
    assert "We zijn even bezig" in antwoord.content.decode()
    assert "Content-Security-Policy" in antwoord


def test_onderhoud_is_geen_fout_voor_de_bewaking(client, settings, caplog):
    settings.ONDERHOUDSMODUS = True
    with caplog.at_level(logging.WARNING):
        client.get("/voorbeeld")
    assert not [r for r in caplog.records if r.levelno >= logging.ERROR]


@pytest.mark.eis("NFR-BES-05", "FR-OPN-04")
def test_gezondheidscheck_werkt_tijdens_onderhoud(client, settings):
    settings.ONDERHOUDSMODUS = True
    assert client.get("/gezond").status_code == 200


def test_zonder_onderhoudsmodus_gewoon_de_pagina(client, settings):
    settings.ONDERHOUDSMODUS = False
    assert client.get("/voorbeeld").status_code == 200
