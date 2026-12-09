import time

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from kern.middleware import _tel
from kern.models import Beveiligingslog, Snelheidsteller

pytestmark = [pytest.mark.django_db, pytest.mark.eis("SEC-SRV-02")]


@pytest.fixture(autouse=True)
def limiet_van_drie(settings):
    settings.SNELHEIDSLIMIET_PER_MINUUT = 3


def test_boven_de_limiet_volgt_429(client):
    assert [client.get("/voorbeeld").status_code for _ in range(3)] == [200, 200, 200]
    antwoord = client.get("/voorbeeld")
    assert antwoord.status_code == 429
    assert antwoord["Retry-After"] == "60"
    assert "Content-Security-Policy" in antwoord


def test_limiet_geldt_per_ip_adres_van_caddy(client):
    for _ in range(3):
        client.get("/voorbeeld", HTTP_X_FORWARDED_FOR="203.0.113.7")
    assert client.get("/voorbeeld", HTTP_X_FORWARDED_FOR="203.0.113.7").status_code == 429
    assert client.get("/voorbeeld", HTTP_X_FORWARDED_FOR="203.0.113.8").status_code == 200


def test_vervalst_eerste_adres_helpt_niet(client):
    """Alleen de laatste waarde komt van Caddy; wat een bezoeker zelf meestuurt telt niet."""
    for nep in ("1.1.1.1", "2.2.2.2", "3.3.3.3"):
        client.get("/voorbeeld", HTTP_X_FORWARDED_FOR=f"{nep}, 203.0.113.9")
    antwoord = client.get("/voorbeeld", HTTP_X_FORWARDED_FOR="4.4.4.4, 203.0.113.9")
    assert antwoord.status_code == 429


def test_ipv6_telt_per_blok_van_een_aansluiting(client):
    """Een aansluiting kan elk adres uit haar /64-blok gebruiken; dat omzeilt de limiet niet."""
    for eind in ("1", "2", "3"):
        client.get("/voorbeeld", HTTP_X_FORWARDED_FOR=f"2001:db8:0:1::{eind}")
    assert client.get("/voorbeeld", HTTP_X_FORWARDED_FOR="2001:db8:0:1::4").status_code == 429
    assert client.get("/voorbeeld", HTTP_X_FORWARDED_FOR="2001:db8:0:2::1").status_code == 200


def test_gezondheidscheck_telt_niet_mee(client):
    for _ in range(5):
        client.get("/gezond")
    assert client.get("/voorbeeld").status_code == 200


def test_tellen_is_een_databasevraag():
    """NFR-PRF-06: de limiet telt op elke pagina mee, dus één vraag en niet zeven (ADR 0037)."""
    minuut = int(time.time() // 60)
    _tel("203.0.113.20", minuut)
    with CaptureQueriesContext(connection) as vragen:
        assert _tel("203.0.113.20", minuut) == 2
    assert len(vragen) == 1


def test_oude_minuten_gaan_weg_en_tellen_opnieuw():
    """Geen IP-adressen bewaren langer dan nodig: de eerste telling van een minuut ruimt op."""
    _tel("203.0.113.21", 100)
    _tel("203.0.113.21", 100)
    _tel("203.0.113.22", 100)
    assert _tel("203.0.113.21", 101) == 1
    assert list(Snelheidsteller.objects.values_list("sleutel", "minuut")) == [("203.0.113.21", 101)]


@pytest.mark.eis("SEC-LOG-01")
def test_eerste_verzoek_boven_de_limiet_in_het_beveiligingslog(client):
    """ASVS V16.3.3 (#152): één regel per minuut per adres, zodat een aanval het log niet vult."""
    for _ in range(6):
        client.get("/voorbeeld")
    regel = Beveiligingslog.objects.get()
    assert regel.gebeurtenis == "snelheidslimiet" and regel.ip


@pytest.mark.eis("SEC-SRV-02")
def test_x_forwarded_for_alleen_van_caddy(client, settings):
    """#153 (review #55, H1): een andere container op het netwerk kan geen adres verzinnen."""
    settings.PROXY_ADRES = "172.31.53.2"  # Caddy; de testclient komt van 127.0.0.1
    for nep in ("203.0.113.1", "203.0.113.2", "203.0.113.3"):
        client.get("/voorbeeld", HTTP_X_FORWARDED_FOR=nep)
    assert client.get("/voorbeeld", HTTP_X_FORWARDED_FOR="203.0.113.4").status_code == 429
    via_caddy = {"REMOTE_ADDR": "172.31.53.2", "HTTP_X_FORWARDED_FOR": "203.0.113.4"}
    assert client.get("/voorbeeld", **via_caddy).status_code == 200
