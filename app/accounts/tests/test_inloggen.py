"""Inloggen, uitloggen, sessies en afremmen (FR-ACC-03/04/06, SEC-AUT-03/07/11, SEC-SES)."""

import secrets

import pytest
from django.contrib.sessions.models import Session
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.utils import timezone

from accounts.models import BekendApparaat, Gebruiker
from accounts.tests.conftest import Klok
from meldingen.models import Uitgaand

pytestmark = pytest.mark.django_db
WACHTWOORD = secrets.token_urlsafe(16)  # per testrun anders; nooit een vaste waarde
FOUT = secrets.token_urlsafe(16)
PUBLIEK = "8.8.8.8"


def maak(
    email: str = "student@voorbeeld.test", rol: str = "student", bevestigd: bool = True
) -> Gebruiker:
    nu = timezone.now()
    gebruiker = Gebruiker.objects.create_user(
        email=email,
        wachtwoord=WACHTWOORD,
        naam="Sita",
        herkomst="anders",
        leeftijd_bevestigd=True,
        toestemming_op=nu,
        toestemming_versie="test",
        email_bevestigd=nu if bevestigd else None,
    )
    Gebruiker.objects.filter(pk=gebruiker.pk).update(rol=rol)
    return gebruiker


def inloggen(
    client,
    email: str = "student@voorbeeld.test",
    wachtwoord: str = WACHTWOORD,
    ip: str = "127.0.0.1",
    **extra,
):
    gegevens = {"email": email, "wachtwoord": wachtwoord, **extra}
    return client.post("/inloggen/", gegevens, REMOTE_ADDR=ip)


@pytest.mark.eis("FR-ACC-04", "SEC-SES-05")
def test_inloggen_en_uitloggen(client):
    maak()
    antwoord = inloggen(client)
    assert antwoord.status_code == 302 and antwoord["Location"] == "/pad/"
    assert "Welkom, Sita" in client.get("/pad/").content.decode()
    sessie = client.session.session_key
    uit = client.post("/uitloggen/")
    assert uit["Location"] == "/inloggen/?uitgelogd"
    assert uit["Clear-Site-Data"] == '"cache", "storage"'  # ASVS V14.3.1 (#54)
    assert client.get("/pad/")["Location"].startswith("/inloggen/")
    assert not Session.objects.filter(session_key=sessie).exists()


@pytest.mark.eis("SEC-SES-01", "SEC-SES-02")
def test_nieuwe_sessie_id_en_veilige_cookie(client):
    maak()
    client.get("/inloggen/")
    client.session.save()
    voor = client.session.session_key
    antwoord = inloggen(client, blijven="on")
    cookie = antwoord.cookies["sessionid"]
    assert client.session.session_key != voor
    assert cookie["httponly"] and cookie["samesite"] == "Lax"
    assert cookie["max-age"] == 14 * 24 * 3600


def test_uitloggen_alleen_met_post(client):
    assert client.get("/uitloggen/").status_code == 405


@pytest.mark.eis("FR-ACC-06", "SEC-AUT-07")
def test_zelfde_melding_voor_onbekend_adres_en_fout_wachtwoord(client):
    maak()
    onbekend = inloggen(client, email="niemand@voorbeeld.test").content.decode()
    fout = inloggen(client, wachtwoord=FOUT).content.decode()
    melding = "Dit e-mailadres en wachtwoord horen niet bij elkaar."
    assert melding in onbekend and melding in fout


@pytest.mark.eis("FR-ACC-03")
def test_onbevestigd_inloggen_geeft_melding(client):
    maak(bevestigd=False)
    assert "Bevestig eerst je e-mailadres" in inloggen(client).content.decode()
    assert "_auth_user_id" not in client.session


def test_next_alleen_naar_de_eigen_site(client):
    maak()
    assert inloggen(client, next="/voorbeeld")["Location"] == "/voorbeeld"
    client.post("/uitloggen/")
    assert inloggen(client, next="https://kwaad.test/")["Location"] == "/pad/"


def _fouten(client, klok: Klok, aantal: int, **kwargs: str) -> None:
    for _ in range(aantal):
        inloggen(client, wachtwoord=FOUT, **kwargs)
        klok.verder(120)  # ruim na de oplopende wachttijd


@pytest.mark.eis("SEC-AUT-03")
def test_student_wacht_na_5_en_is_geblokkeerd_na_10_foute_pogingen(client, klok):
    maak()
    _fouten(client, klok, 5)
    klok.nu -= 120
    antwoord = inloggen(client)
    assert antwoord.status_code == 429 and "Te veel pogingen" in antwoord.content.decode()
    klok.verder(120)
    _fouten(client, klok, 5)
    assert inloggen(client).status_code == 429  # ook met het goede wachtwoord
    klok.verder(15 * 60)
    assert inloggen(client).status_code == 302


@pytest.mark.eis("SEC-AUT-11")
def test_leraar_wacht_na_3_en_is_een_uur_geblokkeerd_na_5_met_mail(client, klok):
    maak("loes@voorbeeld.test", rol="leraar")
    _fouten(client, klok, 4, email="loes@voorbeeld.test")
    assert not Uitgaand.objects.exists()
    _fouten(client, klok, 1, email="loes@voorbeeld.test")
    assert Uitgaand.objects.get().sjabloon == "leraar_geblokkeerd"
    klok.verder(50 * 60)
    assert inloggen(client, email="loes@voorbeeld.test").status_code == 429
    klok.verder(10 * 60)
    assert inloggen(client, email="loes@voorbeeld.test").status_code == 302


@pytest.mark.eis("SEC-AUT-11")
def test_veel_andere_tellingen_wissen_de_telling_van_de_leraar_niet(client, klok):
    """Boven MAX_ENTRIES wist de cache een derde van de regels; met verzonnen adressen zou een
    aanvaller zo de telling van de leraar kunnen laten verdwijnen (#110)."""
    maak("loes@voorbeeld.test", rol="leraar")
    _fouten(client, klok, 4, email="loes@voorbeeld.test")
    for n in range(400):
        cache.set(f"inloggen:email:zz{n}@voorbeeld.test", {"fouten": 1, "laatst": klok.nu}, 900)
    _fouten(client, klok, 1, email="loes@voorbeeld.test")
    assert Uitgaand.objects.get().sjabloon == "leraar_geblokkeerd"


@pytest.mark.eis("SEC-AUT-03")
def test_ip_adres_geblokkeerd_na_10_foute_pogingen_op_verschillende_adressen(client, klok):
    maak()
    for n in range(10):
        _fouten(client, klok, 1, email=f"poging{n}@voorbeeld.test", ip=PUBLIEK)
    assert inloggen(client, ip=PUBLIEK).status_code == 429
    assert inloggen(client, ip="9.9.9.9").status_code == 302


def test_intern_docker_adres_telt_niet_per_ip(client, klok):
    maak()
    for n in range(10):
        _fouten(client, klok, 1, email=f"poging{n}@voorbeeld.test", ip="172.18.0.1")
    assert inloggen(client, ip="172.18.0.1").status_code == 302


@pytest.mark.eis("SEC-AUT-11")
def test_bekend_apparaat_van_de_leraar_omzeilt_de_blokkade_per_account(client, klok):
    """Wie het adres van de leraar kent, sluit haar met foute pogingen niet buiten (#55, M6)."""
    leraar = maak("loes@voorbeeld.test", rol="leraar")
    kenmerk = secrets.token_urlsafe(16)
    BekendApparaat.nieuw(leraar, kenmerk)
    _fouten(client, klok, 5, email="loes@voorbeeld.test")
    assert inloggen(client, email="loes@voorbeeld.test").status_code == 429
    client.cookies["apparaat"] = secrets.token_urlsafe(16)  # onbekend kenmerk helpt niet
    assert inloggen(client, email="loes@voorbeeld.test").status_code == 429
    client.cookies["apparaat"] = kenmerk
    assert inloggen(client, email="loes@voorbeeld.test").status_code == 302


@pytest.mark.eis("SEC-AUT-03")
def test_geen_mailadres_in_de_cachetabel(client, klok):
    """De cachetabel gaat mee in back-ups; daarom alleen een hash van het adres (#55, M2)."""
    _fouten(client, klok, 1, email="geheim@voorbeeld.test")
    with connection.cursor() as cursor:
        cursor.execute("SELECT cache_key FROM cache")
        sleutels = [rij[0] for rij in cursor.fetchall()]
    assert sleutels and not any("geheim" in sleutel for sleutel in sleutels)


def test_te_lang_wachtwoord_geeft_een_melding_en_geen_hashwerk(client):
    """Argon2 over een wachtwoord van megabytes kost veel rekentijd (#55, L7)."""
    maak()
    antwoord = inloggen(client, wachtwoord="x" * 200)
    assert antwoord.status_code == 200 and "_auth_user_id" not in client.session


@pytest.mark.eis("SEC-SES-03")
def test_student_zonder_ingelogd_blijven_na_2_uur_stilte_uitgelogd(client, klok):
    maak()
    inloggen(client)
    klok.verder(110 * 60)
    assert client.get("/pad/").status_code == 200
    klok.verder(121 * 60)
    assert client.get("/pad/").status_code == 302


@pytest.mark.eis("SEC-SES-03")
def test_student_met_ingelogd_blijven_14_dagen(client, klok):
    maak()
    inloggen(client, blijven="on")
    klok.verder(13 * 24 * 3600)
    assert client.get("/pad/").status_code == 200
    klok.verder(2 * 24 * 3600)
    assert client.get("/pad/").status_code == 302


@pytest.mark.eis("SEC-SES-04")
def test_leraar_na_30_minuten_stilte_en_na_8_uur_uitgelogd(client, klok):
    maak("loes@voorbeeld.test", rol="leraar")
    inloggen(client, email="loes@voorbeeld.test", blijven="on")
    klok.verder(31 * 60)
    assert client.get("/pad/").status_code == 302
    inloggen(client, email="loes@voorbeeld.test")
    for _ in range(24):  # elke 20 minuten actief, 8 uur lang
        klok.verder(20 * 60)
        assert client.get("/pad/").status_code == 200
    klok.verder(20 * 60)
    assert client.get("/pad/").status_code == 302


@pytest.mark.eis("SEC-SES-05")
def test_ander_wachtwoord_beeindigt_de_sessie(client):
    gebruiker = maak()
    inloggen(client)
    gebruiker.set_password(secrets.token_urlsafe(16))
    gebruiker.save()
    assert client.get("/pad/").status_code == 302


@pytest.mark.eis("SEC-SES-02")
def test_rolwijziging_beeindigt_de_sessie(client):
    maak()
    inloggen(client)
    call_command("zet_rol", "student@voorbeeld.test", "leraar")
    assert client.get("/pad/").status_code == 302


def test_testaccount_is_bevestigd(monkeypatch):
    monkeypatch.setattr("getpass.getpass", lambda prompt: WACHTWOORD)
    call_command("maak_testaccount", "Proef@Voorbeeld.test", "Proef")
    gebruiker = Gebruiker.objects.get(email="proef@voorbeeld.test")
    assert gebruiker.email_bevestigd and gebruiker.check_password(WACHTWOORD)


def test_testaccount_niet_op_productie_en_niet_te_kort(monkeypatch):
    monkeypatch.setattr("getpass.getpass", lambda prompt: "kort")
    with pytest.raises(CommandError, match="12 tekens"):
        call_command("maak_testaccount", "proef@voorbeeld.test", "Proef")
    monkeypatch.setenv("OMGEVING", "prod")
    with pytest.raises(CommandError, match="productie"):
        call_command("maak_testaccount", "proef@voorbeeld.test", "Proef")
