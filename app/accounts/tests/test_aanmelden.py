"""Aanmelden (FR-ACC-01/02/06/10/12, SEC-AUT-01/12, SEC-INV-01)."""

import gzip
import secrets
from datetime import timedelta
from pathlib import Path

import django.contrib.auth
import pytest
from django.conf import settings
from django.utils import timezone

from accounts.models import Gebruiker, Token
from accounts.tests.conftest import Klok
from kern.models import Beveiligingslog
from meldingen.models import Uitgaand

pytestmark = pytest.mark.django_db
WACHTWOORD = secrets.token_urlsafe(16)  # per testrun anders; nooit een vaste waarde
PUBLIEK = "8.8.8.8"
MELDING_VINKJE = "Zonder dit vinkje kunnen we geen account maken."


def aanmelden(client, ip: str = "127.0.0.1", **anders: str):
    gegevens = {
        "naam": "Sita",
        "email": "sita@voorbeeld.test",
        "wachtwoord": WACHTWOORD,
        "herkomst": "tempel",
        "leeftijd": "on",
        "toestemming": "on",
        "website": "",
        **anders,
    }
    return client.post(
        "/aanmelden/", {k: v for k, v in gegevens.items() if v is not None}, REMOTE_ADDR=ip
    )


@pytest.mark.eis("FR-ACC-01", "FR-ACC-02")
def test_aanmelden_maakt_een_onbevestigd_account_en_een_bevestigingsmail(client):
    antwoord = aanmelden(client)
    assert antwoord["Location"] == "/aanmelden/verstuurd/"
    gebruiker = Gebruiker.objects.get()
    assert (gebruiker.email, gebruiker.naam, gebruiker.herkomst) == (
        "sita@voorbeeld.test",
        "Sita",
        "tempel",
    )
    assert gebruiker.check_password(WACHTWOORD) and gebruiker.email_bevestigd is None
    assert gebruiker.toestemming_versie == settings.PRIVACY_VERSIE != "concept"
    assert timezone.now() - gebruiker.toestemming_op < timedelta(minutes=1)
    mail = Uitgaand.objects.get()
    assert (mail.aan, mail.sjabloon) == ("sita@voorbeeld.test", "bevestigen")
    assert "http://testserver/bevestig/" in mail.tekst
    assert "Sita" not in mail.tekst + mail.html  # geen naam in de mailwachtrij (#55, H1)
    token = Token.objects.get(gebruiker=gebruiker, soort=Token.Soort.BEVESTIGEN)
    assert timedelta(hours=23) < token.verloopt_op - timezone.now() <= timedelta(hours=24)
    assert "Kijk in je mail" in client.get("/aanmelden/verstuurd/").content.decode()


@pytest.mark.eis("FR-ACC-02")
@pytest.mark.parametrize("vinkje", ["leeftijd", "toestemming"])
def test_zonder_vinkje_geen_account(client, vinkje):
    antwoord = aanmelden(client, **{vinkje: None})
    assert antwoord.status_code == 200 and MELDING_VINKJE in antwoord.content.decode()
    assert not Gebruiker.objects.exists() and not Uitgaand.objects.exists()


def _veelgebruikt() -> str:
    lijst = Path(django.contrib.auth.__file__).parent / "common-passwords.txt.gz"
    regels = gzip.decompress(lijst.read_bytes()).decode().splitlines()
    return next(w for w in regels if len(w) >= 12)


@pytest.mark.eis("SEC-AUT-01")
def test_te_kort_of_veelgebruikt_wachtwoord_geweigerd(client):
    kort = aanmelden(client, wachtwoord=secrets.token_hex(5)[:9]).content.decode()
    assert "te kort: gebruik minstens 12 tekens" in kort
    assert "te algemeen" in aanmelden(client, wachtwoord=_veelgebruikt()).content.decode()
    # Woorden van deze site, ook met hoofdletters midden in een zin (ASVS V6.2.11, #152).
    for zin in ("Ik zing de HANUMAN elke dag", f"chalisa-{secrets.token_hex(4)}"):
        assert "woorden van deze site" in aanmelden(client, wachtwoord=zin).content.decode()


@pytest.mark.eis("SEC-AUT-01")
def test_gelekt_wachtwoord_buiten_de_lijst_van_django_geweigerd(client):
    """ASVS V6.2.12 (#154): de eigen lijst van gelekte wachtwoorden, niet alleen die van Django."""
    eigen = Path(settings.BASE_DIR) / "accounts" / "gelekte-wachtwoorden.txt.gz"
    regels = gzip.decompress(eigen.read_bytes()).decode().splitlines()
    django_lijst = Path(django.contrib.auth.__file__).parent / "common-passwords.txt.gz"
    van_django = set(gzip.decompress(django_lijst.read_bytes()).decode().splitlines())
    assert len(regels) > 40_000 and all(len(w) >= 12 for w in regels)
    gelekt = next(w for w in regels if w not in van_django and "hanuman" not in w)
    assert "te algemeen" in aanmelden(client, wachtwoord=gelekt.upper()).content.decode()
    assert not Gebruiker.objects.exists()


@pytest.mark.eis("FR-ACC-06")
def test_bestaand_adres_geeft_hetzelfde_vervolg_en_een_andere_mail(client):
    aanmelden(client)
    Uitgaand.objects.all().delete()
    antwoord = aanmelden(client, email="Sita@Voorbeeld.test", naam="Indringer")
    assert antwoord["Location"] == "/aanmelden/verstuurd/"
    assert Gebruiker.objects.get().naam == "Sita"
    assert Uitgaand.objects.get().sjabloon == "al_aangemeld"
    assert Token.objects.count() == 1


@pytest.mark.eis("FR-ACC-12", "SEC-LOG-01")
def test_ingevuld_lokveld_geeft_geen_account_maar_wel_een_nette_pagina(client):
    assert aanmelden(client, website="https://spam.test")["Location"] == "/aanmelden/verstuurd/"
    # ASVS V16.3.3 (#152): de poging staat in het beveiligingslog, zonder adres.
    regel = Beveiligingslog.objects.get()
    assert regel.gebeurtenis == "lokveld" and "spam" not in str(regel.extra)
    assert not Gebruiker.objects.exists() and not Uitgaand.objects.exists()


@pytest.mark.eis("FR-ACC-12", "SEC-AUT-12", "SEC-LOG-01")
def test_zesde_aanmelding_per_ip_binnen_het_uur_geweigerd(client, klok: Klok):
    for n in range(5):
        assert aanmelden(client, ip=PUBLIEK, email=f"s{n}@voorbeeld.test").status_code == 302
    antwoord = aanmelden(client, ip=PUBLIEK, email="s5@voorbeeld.test")
    assert antwoord.status_code == 429 and "te veel aanmeldingen" in antwoord.content.decode()
    assert Beveiligingslog.objects.filter(gebeurtenis="aanmeldlimiet").count() == 1  # V16.3.3
    assert aanmelden(client, ip="9.9.9.9", email="s6@voorbeeld.test").status_code == 302
    klok.verder(3601)
    assert aanmelden(client, ip=PUBLIEK, email="s7@voorbeeld.test").status_code == 302
    assert Gebruiker.objects.count() == 7


@pytest.mark.eis("FR-ACC-10")
def test_rol_meesturen_maakt_geen_leraar(client):
    aanmelden(client, rol="leraar")
    assert Gebruiker.objects.get().rol == Gebruiker.Rol.STUDENT


@pytest.mark.eis("SEC-INV-01")
def test_te_lange_naam_en_onbekende_herkomst_geweigerd(client):
    assert aanmelden(client, naam="a" * 81).status_code == 200
    assert aanmelden(client, herkomst="televisie").status_code == 200
    assert not Gebruiker.objects.exists()


def test_ingelogd_gaat_door_naar_het_pad(client):
    aanmelden(client)
    Gebruiker.objects.update(email_bevestigd=timezone.now())
    client.post("/inloggen/", {"email": "sita@voorbeeld.test", "wachtwoord": WACHTWOORD})
    assert client.get("/aanmelden/")["Location"] == "/pad/"
