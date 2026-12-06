import io
import json
import logging

import pytest
from django.http import HttpRequest
from django.urls import path

import config.urls
from kern.logboek import JsonOpmaak, kort_ip
from kern.rechten import openbaar

# Elke pagina telt mee in de snelheidslimiet, en die staat in de databasecache.
pytestmark = pytest.mark.django_db


@openbaar
def kapot(request: HttpRequest, sleutel: str):
    raise ValueError(f"invoer van een student: {sleutel}")


# De echte adressen erbij: de foutpagina linkt in de voettekst naar privacy en de andere pagina's.
urlpatterns = [path("kapot/<str:sleutel>", kapot), *config.urls.urlpatterns]


@pytest.fixture
def logboek():
    """Vangt wat het logboek schrijft, met de echte opmaak."""
    uitvoer = io.StringIO()
    handler = logging.StreamHandler(uitvoer)
    handler.setFormatter(JsonOpmaak())
    logging.getLogger().addHandler(handler)
    yield lambda: [json.loads(r) for r in uitvoer.getvalue().splitlines()]
    logging.getLogger().removeHandler(handler)


@pytest.mark.eis("SEC-LOG-02", "NFR-PRV-02")
def test_onbekende_pagina_logt_route_en_kort_ip_maar_geen_link(client, settings, logboek):
    settings.DEBUG = False
    client.get(
        "/wachtwoord/reset/geheim-token-123/?email=iemand@example.test",
        HTTP_X_FORWARDED_FOR="203.0.113.77",
    )
    (regel,) = [r for r in logboek() if r["module"] == "django.request"]
    assert regel["gebeurtenis"] == "404 GET (onbekende route)"
    assert regel["ip"] == "203.0.113.0/24"
    assert len(regel["verzoek"]) == 12 and regel["gebruiker"] is None
    assert set(regel) >= {"tijd", "niveau", "module"}
    tekst = json.dumps(logboek())
    assert "geheim-token" not in tekst and "iemand@example.test" not in tekst and ".77" not in tekst


@pytest.mark.eis("SEC-LOG-02", "SEC-LOG-04", "NFR-PRV-02")
@pytest.mark.urls(__name__)
def test_fout_toont_geen_details_en_logt_soort_zonder_invoer(client, settings, logboek):
    settings.DEBUG = False
    client.raise_request_exception = False
    antwoord = client.get("/kapot/geheime-sleutel")
    assert antwoord.status_code == 500
    pagina = antwoord.content.decode()
    assert "Er ging iets mis" in pagina
    assert "ValueError" not in pagina and "Traceback" not in pagina
    (regel,) = [r for r in logboek() if r["niveau"] == "ERROR"]
    assert regel["gebeurtenis"] == "500 GET kapot/<str:sleutel>"
    assert regel["fout"] == "ValueError"
    assert "kapot" in regel["stapel"]  # waar het misging, wel
    assert "geheime-sleutel" not in json.dumps(logboek())


@pytest.mark.eis("SEC-LOG-04")
def test_onbekende_pagina_toont_eigen_foutpagina(client, settings):
    settings.DEBUG = False
    antwoord = client.get("/bestaat-niet")
    assert antwoord.status_code == 404
    assert "Pagina niet gevonden" in antwoord.content.decode()


@pytest.mark.parametrize(
    ("ip", "kort"),
    [("2001:db8:1234:5678::1", "2001:db8:1234::/48"), ("geen-ip", ""), ("", "")],
)
def test_kort_ip(ip, kort):
    assert kort_ip(ip) == kort
