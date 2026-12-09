"""Mijn account: naam, wachtwoord en e-mailadres wijzigen (FR-ACC-07, SEC-AUT-08)."""

import re
import secrets
from datetime import timedelta

import pytest
from django.test import Client

from accounts.models import Gebruiker, Token
from accounts.tests.test_inloggen import FOUT, WACHTWOORD, inloggen, maak
from kern.beveiliging import Soort
from kern.models import Beveiligingslog
from kern.tests.toegang import A, B
from meldingen.models import Uitgaand

pytestmark = pytest.mark.django_db
NIEUW_ADRES = "nieuw@voorbeeld.test"


def wijzig_wachtwoord(client, huidig: str, nieuw: str):
    gegevens = {"onderdeel": "wachtwoord", "huidig": huidig, "wachtwoord": nieuw}
    return client.post("/account/", gegevens)


def wijzig_email(client, nieuw: str = NIEUW_ADRES, huidig: str = WACHTWOORD):
    return client.post("/account/", {"onderdeel": "email", "email": nieuw, "huidig": huidig})


def link(mail: Uitgaand) -> str:
    return re.search(r"https?://[^/\s]+(/\S+)", mail.tekst).group(1)


@pytest.mark.eis("SEC-SES-05")
def test_uitloggen_op_elke_pagina_na_inloggen(client, client_a, client_leraar):
    """ASVS V7.4.4 (#152): ook op de leraarsschermen, niet voor wie niet ingelogd is."""
    knop = 'action="/uitloggen/"'
    for adres in ("/pad/", "/reflecties/", "/reciteren/", "/account/", "/privacy/"):
        assert knop in client_a.get(adres).content.decode(), adres
    for adres in ("/leraar/", "/leraar/feedback/"):
        assert knop in client_leraar.get(adres).content.decode(), adres
    assert knop not in client.get("/privacy/").content.decode()


def test_alleen_ingelogd(client):
    assert client.get("/account/")["Location"].startswith("/inloggen/?next=/account/")


@pytest.mark.eis("FR-ACC-07")
def test_mijn_pad_linkt_naar_mijn_account_en_dat_naar_tweestap(client_a):
    assert 'href="/account/"' in client_a.get("/pad/").content.decode()
    assert 'href="/account/tweestap/"' in client_a.get("/account/").content.decode()


@pytest.mark.eis("FR-ACC-07")
def test_naam_wijzigen(client_a, student_a):
    antwoord = client_a.post("/account/", {"onderdeel": "naam", "naam": "Hanuman"})
    assert antwoord["Location"] == "/account/?naam"
    student_a.refresh_from_db()
    assert student_a.naam == "Hanuman"
    assert "Je naam is opgeslagen" in client_a.get("/account/?naam").content.decode()


@pytest.mark.eis("FR-ACC-07", "SEC-AUT-08", "SEC-SES-05")
def test_wachtwoord_wijzigen_vraagt_het_huidige_en_laat_andere_sessies_vervallen(
    client_a, student_a
):
    ander_apparaat = Client()
    inloggen(ander_apparaat, A)
    nieuw = secrets.token_urlsafe(16)

    antwoord = wijzig_wachtwoord(client_a, FOUT, nieuw)
    assert "Dit wachtwoord klopt niet" in antwoord.content.decode()
    student_a.refresh_from_db()
    assert student_a.check_password(WACHTWOORD)

    assert wijzig_wachtwoord(client_a, WACHTWOORD, nieuw)["Location"] == "/account/?wachtwoord"
    student_a.refresh_from_db()
    assert student_a.check_password(nieuw)
    assert client_a.get("/pad/").status_code == 200  # dit apparaat blijft ingelogd
    assert ander_apparaat.get("/pad/")["Location"].startswith("/inloggen/")
    mail = Uitgaand.objects.get(sjabloon="wachtwoord_gewijzigd")
    assert mail.aan == A and "/wachtwoord/vergeten/" in mail.tekst


@pytest.mark.eis("FR-ACC-07", "SEC-AUT-01")
def test_nieuw_wachtwoord_volgt_de_regels_met_nederlandse_melding(client_a, student_a):
    antwoord = wijzig_wachtwoord(client_a, WACHTWOORD, "kort")
    assert "Dit wachtwoord is te kort: gebruik minstens 12 tekens." in antwoord.content.decode()
    student_a.refresh_from_db()
    assert student_a.check_password(WACHTWOORD)
    assert not Uitgaand.objects.filter(sjabloon="wachtwoord_gewijzigd").exists()


@pytest.mark.eis("SEC-AUT-08", "SEC-AUT-03")
def test_foute_huidige_wachtwoorden_worden_afgeremd(client_a, student_a):
    for _ in range(5):
        wijzig_email(client_a, huidig=FOUT)
    assert wijzig_wachtwoord(client_a, WACHTWOORD, secrets.token_urlsafe(16)).status_code == 429
    assert wijzig_email(client_a).status_code == 429
    student_a.refresh_from_db()
    assert student_a.check_password(WACHTWOORD) and student_a.email == A
    assert not Token.objects.filter(soort=Token.Soort.EMAIL_WIJZIGEN).exists()


@pytest.mark.eis("FR-ACC-07", "SEC-AUT-08")
def test_nieuw_adres_pas_actief_na_bevestiging_en_oud_adres_krijgt_melding(client_a, student_a):
    assert "Dit wachtwoord klopt niet" in wijzig_email(client_a, huidig=FOUT).content.decode()
    assert not Uitgaand.objects.exists()

    assert wijzig_email(client_a)["Location"] == "/account/?email"
    student_a.refresh_from_db()
    assert student_a.email == A
    melding = Uitgaand.objects.get(sjabloon="email_wijziging_gemeld")
    assert melding.aan == A and NIEUW_ADRES not in melding.tekst + melding.html
    bevestiging = Uitgaand.objects.get(sjabloon="email_wijzigen")
    assert bevestiging.aan == NIEUW_ADRES

    adres = link(bevestiging)
    assert "Bevestig mijn nieuwe e-mailadres" in client_a.get(adres).content.decode()
    student_a.refresh_from_db()
    assert student_a.email == A  # openen alleen verandert niets

    assert "Je e-mailadres is gewijzigd" in client_a.post(adres).content.decode()
    student_a.refresh_from_db()
    assert student_a.email == NIEUW_ADRES and student_a.email_bevestigd
    assert "werkt niet meer" in client_a.post(adres).content.decode()  # één keer

    client_a.post("/uitloggen/")
    assert inloggen(client_a, A).status_code == 200  # oude adres werkt niet meer
    assert inloggen(client_a, NIEUW_ADRES)["Location"] == "/pad/"


@pytest.mark.eis("FR-ACC-07", "SEC-AUT-06")
def test_wachtwoord_of_adres_wijzigen_laat_herstellinks_vervallen(client_a, student_a):
    """Een herstellink in een oude of gelekte mailbox werkt daarna niet meer (#55, L4)."""
    ruw = Token.maak(student_a, Token.Soort.HERSTELLEN, timedelta(hours=1))
    nieuw = secrets.token_urlsafe(16)
    wijzig_wachtwoord(client_a, WACHTWOORD, nieuw)
    assert Token.geldig(ruw, "herstellen") is None

    ruw = Token.maak(student_a, Token.Soort.HERSTELLEN, timedelta(hours=1))
    wijzig_email(client_a, huidig=nieuw)
    client_a.post(link(Uitgaand.objects.get(sjabloon="email_wijzigen")))
    assert Token.geldig(ruw, "herstellen") is None


@pytest.mark.eis("FR-ACC-07")
def test_nieuwe_aanvraag_laat_de_oude_link_vervallen(client_a):
    wijzig_email(client_a)
    oud = link(Uitgaand.objects.get(sjabloon="email_wijzigen"))
    wijzig_email(client_a, "nog-nieuwer@voorbeeld.test")
    assert "werkt niet meer" in client_a.post(oud).content.decode()
    assert Gebruiker.objects.get(email=A)


@pytest.mark.eis("FR-ACC-07", "FR-ACC-06")
def test_adres_dat_al_in_gebruik_is_verraadt_niets(client_a, student_a, student_b):
    antwoord = wijzig_email(client_a, B)
    assert antwoord["Location"] == "/account/?email"
    assert not Token.objects.filter(soort=Token.Soort.EMAIL_WIJZIGEN).exists()
    assert Uitgaand.objects.get(sjabloon="email_in_gebruik").aan == B
    assert Uitgaand.objects.get(sjabloon="email_wijziging_gemeld").aan == A


@pytest.mark.eis("FR-ACC-07")
def test_adres_dat_intussen_bezet_is_wordt_niet_overgenomen(client_a, student_a):
    wijzig_email(client_a)
    adres = link(Uitgaand.objects.get(sjabloon="email_wijzigen"))
    maak(NIEUW_ADRES)
    assert "al een account met dit e-mailadres" in client_a.post(adres).content.decode()
    student_a.refresh_from_db()
    assert student_a.email == A


@pytest.mark.eis("SEC-LOG-01", "SEC-LOG-02")
def test_wachtwoord_en_email_gewijzigd_staan_in_het_beveiligingslog(client_a, student_a):
    nieuw = secrets.token_urlsafe(16)
    wijzig_wachtwoord(client_a, WACHTWOORD, nieuw)
    wijzig_email(client_a, huidig=nieuw)
    client_a.post("/uitloggen/")
    Client().post(link(Uitgaand.objects.get(sjabloon="email_wijzigen")))  # ander apparaat
    regels = list(Beveiligingslog.objects.values_list("gebeurtenis", "gebruiker_id", "extra"))
    assert (Soort.WACHTWOORD_GEWIJZIGD, student_a.pk, {"via": "mijn_account"}) in [
        (g, i, {k: v for k, v in e.items() if k != "waar"}) for g, i, e in regels
    ]
    assert (Soort.EMAIL_GEWIJZIGD, student_a.pk) in [(g, i) for g, i, _ in regels]
    assert NIEUW_ADRES not in str(regels) and A not in str(regels)


@pytest.mark.eis("SEC-SES-01")
def test_ingelogde_pagina_komt_niet_in_de_browsercache(client):
    """ASVS V14.3.2 (#54): een gedeelde computer bewaart geen kopie van een ingelogde pagina."""
    maak()
    assert "no-store" not in client.get("/").get("Cache-Control", "")
    inloggen(client)
    assert "no-store" in client.get("/reflecties/")["Cache-Control"]
