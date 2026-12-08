"""SEC-INV-01: een nulteken in adres of formulier is 400, geen serverfout (ZAP-bevinding #54)."""

import time

import pytest

from accounts.tests.test_inloggen import maak

pytestmark = [pytest.mark.django_db, pytest.mark.eis("SEC-INV-01")]


@pytest.fixture
def ingelogd(client):
    client.force_login(maak())
    sessie = client.session  # zoals na echt inloggen
    sessie.update({"ingelogd": time.time(), "actief": time.time()})
    sessie.save()
    return client


@pytest.mark.parametrize("adres", ["/vers/%00/", "/feedback/?vers=%00", "/pad/?a%00=1"])
def test_nulteken_in_het_adres_geeft_400(ingelogd, adres):
    antwoord = ingelogd.get(adres)
    assert antwoord.status_code == 400
    assert "Ongeldig teken" in antwoord.content.decode()


def test_nulteken_in_een_formulier_geeft_400(ingelogd):
    assert ingelogd.post("/feedback/", {"vers": "1\x00", "tekst": "Hallo"}).status_code == 400


def test_gewone_invoer_komt_er_gewoon_door(ingelogd):
    assert ingelogd.get("/feedback/?vers=1").status_code == 200
