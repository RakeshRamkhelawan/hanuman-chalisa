import pytest
from django.core.cache import cache

pytestmark = [pytest.mark.django_db, pytest.mark.eis("SEC-SRV-02")]


@pytest.fixture(autouse=True)
def limiet_van_drie(settings):
    settings.SNELHEIDSLIMIET_PER_MINUUT = 3
    cache.clear()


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
