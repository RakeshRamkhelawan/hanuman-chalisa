"""Wachtwoord vergeten (FR-ACC-05/06, SEC-AUT-06/12, SEC-SES-05)."""

import secrets
from datetime import timedelta

import pytest
from django.test import Client
from django.utils import timezone

from accounts.models import Gebruiker, Token
from accounts.tests.conftest import Klok
from meldingen.models import Uitgaand

pytestmark = pytest.mark.django_db
WACHTWOORD = secrets.token_urlsafe(16)  # per testrun anders; nooit een vaste waarde
NIEUW = secrets.token_urlsafe(16)
PUBLIEK = "8.8.8.8"
WERKT_NIET = "Deze link werkt niet meer"
VERSTUURD = "/wachtwoord/vergeten/?verstuurd"


@pytest.fixture
def sita() -> Gebruiker:
    return Gebruiker.objects.create_user(
        email="sita@voorbeeld.test",
        wachtwoord=WACHTWOORD,
        naam="Sita",
        herkomst="anders",
        leeftijd_bevestigd=True,
        toestemming_op=timezone.now(),
        toestemming_versie="test",
        email_bevestigd=timezone.now(),
    )


def vraag(client, email: str = "sita@voorbeeld.test", ip: str = "127.0.0.1"):
    return client.post("/wachtwoord/vergeten/", {"email": email}, REMOTE_ADDR=ip)


def link_uit_mail() -> str:
    return Uitgaand.objects.get().tekst.split("http://testserver")[1].split()[0]


def inloggen(client, wachtwoord: str):
    return client.post("/inloggen/", {"email": "sita@voorbeeld.test", "wachtwoord": wachtwoord})


@pytest.mark.eis("FR-ACC-05", "SEC-AUT-06", "SEC-SES-05")
def test_herstellink_werkt_een_keer_en_beeindigt_alle_sessies(client, sita):
    elders = Client()
    inloggen(elders, WACHTWOORD)
    assert elders.get("/pad/").status_code == 200
    assert vraag(client)["Location"] == VERSTUURD
    adres = link_uit_mail()
    assert adres.startswith("/wachtwoord/nieuw/")
    assert "Nieuw wachtwoord" in client.get(adres).content.decode()  # openen gebruikt niets op
    assert client.post(adres, {"wachtwoord": NIEUW})["Location"] == "/inloggen/?gewijzigd"
    assert "Je wachtwoord is gewijzigd" in client.get("/inloggen/?gewijzigd").content.decode()
    assert elders.get("/pad/").status_code == 302
    assert (
        WERKT_NIET in client.post(adres, {"wachtwoord": secrets.token_urlsafe(16)}).content.decode()
    )
    assert inloggen(client, WACHTWOORD).status_code == 200
    assert inloggen(client, NIEUW)["Location"] == "/pad/"


@pytest.mark.eis("FR-ACC-05", "SEC-AUT-06")
def test_herstellink_na_1_uur_ongeldig(client, sita):
    vraag(client)
    token = Token.objects.get(soort=Token.Soort.HERSTELLEN)
    assert timedelta(minutes=59) < token.verloopt_op - timezone.now() <= timedelta(hours=1)
    Token.objects.update(verloopt_op=timezone.now() - timedelta(seconds=1))
    assert WERKT_NIET in client.post(link_uit_mail(), {"wachtwoord": NIEUW}).content.decode()
    sita.refresh_from_db()
    assert sita.check_password(WACHTWOORD)


@pytest.mark.eis("FR-ACC-06")
def test_zelfde_melding_voor_bestaand_en_onbekend_adres(client, sita):
    bestaand, onbekend = vraag(client), vraag(client, email="niemand@voorbeeld.test")
    assert bestaand["Location"] == onbekend["Location"] == VERSTUURD
    assert Uitgaand.objects.get().aan == "sita@voorbeeld.test"
    tekst = client.get(VERSTUURD).content.decode()
    assert "Als er een account is met dit e-mailadres" in tekst


def test_geblokkeerd_account_krijgt_geen_herstellink(client, sita):
    Gebruiker.objects.filter(pk=sita.pk).update(geblokkeerd=True)
    assert vraag(client)["Location"] == VERSTUURD
    assert not Uitgaand.objects.exists()


@pytest.mark.eis("SEC-AUT-12")
def test_herstel_hooguit_5_keer_per_uur_per_adres_en_per_ip(client, sita):
    for _ in range(5):
        assert vraag(client).status_code == 302
    antwoord = vraag(client)
    assert antwoord.status_code == 429 and "Te veel aanvragen" in antwoord.content.decode()
    for n in range(5):
        vraag(client, email=f"a{n}@voorbeeld.test", ip=PUBLIEK)
    assert vraag(client, email="b@voorbeeld.test", ip=PUBLIEK).status_code == 429


@pytest.mark.eis("SEC-AUT-01")
def test_nieuw_wachtwoord_volgt_de_regels_en_de_link_blijft_dan_geldig(client, sita):
    vraag(client)
    adres = link_uit_mail()
    kort = client.post(adres, {"wachtwoord": secrets.token_hex(5)[:9]}).content.decode()
    assert "te kort: gebruik minstens 12 tekens" in kort
    assert client.post(adres, {"wachtwoord": NIEUW})["Location"] == "/inloggen/?gewijzigd"


def test_herstel_bevestigt_het_adres_en_heft_een_blokkade_op(client, sita, klok: Klok):
    Gebruiker.objects.filter(pk=sita.pk).update(email_bevestigd=None)
    for _ in range(10):
        inloggen(client, secrets.token_urlsafe(16))
        klok.verder(120)  # ruim na de oplopende wachttijd
    assert inloggen(client, WACHTWOORD).status_code == 429
    vraag(client)
    client.post(link_uit_mail(), {"wachtwoord": NIEUW})
    sita.refresh_from_db()
    assert sita.email_bevestigd is not None
    assert inloggen(client, NIEUW)["Location"] == "/pad/"


def test_inlogscherm_wijst_naar_wachtwoord_vergeten(client):
    assert 'href="/wachtwoord/vergeten/"' in client.get("/inloggen/").content.decode()
