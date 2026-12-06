"""E-mailbevestiging (FR-ACC-03, SEC-AUT-06)."""

import secrets
from datetime import timedelta

import pytest
from django.utils import timezone

from accounts.models import Gebruiker, Token
from meldingen.models import Uitgaand

pytestmark = pytest.mark.django_db
WACHTWOORD = secrets.token_urlsafe(16)  # per testrun anders; nooit een vaste waarde
PUBLIEK = "8.8.8.8"
WERKT_NIET = "Deze link werkt niet meer"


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
    )


def link(gebruiker: Gebruiker) -> str:
    return f"/bevestig/{Token.maak(gebruiker, Token.Soort.BEVESTIGEN, timedelta(hours=24))}/"


@pytest.mark.eis("FR-ACC-03", "SEC-AUT-06")
def test_link_werkt_een_keer_en_daarna_kun_je_inloggen(client, sita):
    adres = link(sita)
    assert "Bevestig mijn e-mailadres" in client.get(adres).content.decode()
    sita.refresh_from_db()
    assert sita.email_bevestigd is None  # openen alleen verandert niets
    assert client.post(adres)["Location"] == "/inloggen/?bevestigd"
    sita.refresh_from_db()
    assert sita.email_bevestigd is not None
    assert "Je e-mailadres is bevestigd" in client.get("/inloggen/?bevestigd").content.decode()
    assert WERKT_NIET in client.post(adres).content.decode()
    inlog = {"email": "sita@voorbeeld.test", "wachtwoord": WACHTWOORD}
    assert client.post("/inloggen/", inlog)["Location"] == "/pad/"


@pytest.mark.eis("FR-ACC-03", "SEC-AUT-06")
def test_link_na_24_uur_ongeldig(client, sita):
    adres = link(sita)
    Token.objects.update(verloopt_op=timezone.now() - timedelta(seconds=1))
    assert WERKT_NIET in client.post(adres).content.decode()
    sita.refresh_from_db()
    assert sita.email_bevestigd is None


@pytest.mark.eis("SEC-AUT-06")
def test_onbekende_link_werkt_niet(client):
    assert WERKT_NIET in client.get(f"/bevestig/{secrets.token_urlsafe(32)}/").content.decode()


@pytest.mark.eis("FR-ACC-03")
def test_opnieuw_versturen_geeft_een_nieuwe_link_en_de_oude_vervalt(client, sita):
    oud = link(sita)
    antwoord = client.post("/bevestig/opnieuw/", {"email": "Sita@voorbeeld.test"})
    assert antwoord["Location"] == "/aanmelden/verstuurd/"
    mail = Uitgaand.objects.get()
    assert mail.sjabloon == "bevestigen" and "http://testserver/bevestig/" in mail.tekst
    assert WERKT_NIET in client.post(oud).content.decode()
    nieuw = mail.tekst.split("http://testserver")[1].split()[0]
    assert client.post(nieuw)["Location"] == "/inloggen/?bevestigd"


@pytest.mark.eis("FR-ACC-06")
def test_opnieuw_versturen_verraadt_niet_of_een_adres_bestaat(client, sita):
    Gebruiker.objects.filter(pk=sita.pk).update(email_bevestigd=timezone.now())
    for adres in ("sita@voorbeeld.test", "niemand@voorbeeld.test"):
        antwoord = client.post("/bevestig/opnieuw/", {"email": adres})
        assert antwoord["Location"] == "/aanmelden/verstuurd/"
    assert not Uitgaand.objects.exists()


@pytest.mark.eis("SEC-AUT-12")
def test_opnieuw_versturen_hooguit_5_keer_per_uur(client, sita):
    for _ in range(5):
        assert (
            client.post("/bevestig/opnieuw/", {"email": "sita@voorbeeld.test"}).status_code == 302
        )
    antwoord = client.post("/bevestig/opnieuw/", {"email": "sita@voorbeeld.test"})
    assert antwoord.status_code == 429 and "Te veel aanvragen" in antwoord.content.decode()
    for n in range(5):
        client.post("/bevestig/opnieuw/", {"email": f"a{n}@voorbeeld.test"}, REMOTE_ADDR=PUBLIEK)
    andere = client.post("/bevestig/opnieuw/", {"email": "b@voorbeeld.test"}, REMOTE_ADDR=PUBLIEK)
    assert andere.status_code == 429


@pytest.mark.eis("FR-ACC-03")
def test_onbevestigd_inloggen_wijst_naar_een_nieuwe_link(client, sita):
    antwoord = client.post("/inloggen/", {"email": "sita@voorbeeld.test", "wachtwoord": WACHTWOORD})
    assert 'href="/bevestig/opnieuw/"' in antwoord.content.decode()
