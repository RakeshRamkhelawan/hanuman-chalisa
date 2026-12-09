"""Tweestapsverificatie: aanzetten, inloggen met code of herstelcode, uitzetten en de herinnering
voor de leraar (FR-ACC-08/09, SEC-AUT-04)."""

import time

import pytest
from django.utils.html import escape
from django_otp.oath import TOTP
from django_otp.plugins.otp_totp.models import TOTPDevice

from accounts.models import Herstelcode
from accounts.tests.conftest import Klok
from accounts.tests.test_inloggen import FOUT, WACHTWOORD, inloggen, maak
from meldingen.models import Uitgaand

pytestmark = pytest.mark.django_db
LOES = "loes@voorbeeld.test"


def code(apparaat: TOTPDevice) -> str:
    apparaat.refresh_from_db()
    berekening = TOTP(apparaat.bin_key, apparaat.step, apparaat.t0, apparaat.digits, apparaat.drift)
    berekening.time = time.time()  # de klok van de test, net als verify_token
    return f"{berekening.token():0{apparaat.digits}d}"


def zet_aan(client, klok: Klok, email: str = "student@voorbeeld.test") -> list[str]:
    """Logt in, zet tweestapsverificatie aan en logt uit; geeft de herstelcodes."""
    inloggen(client, email=email)
    client.get("/account/tweestap/")
    apparaat = TOTPDevice.objects.get(user__email=email)
    antwoord = client.post("/account/tweestap/", {"code": code(apparaat), "wachtwoord": WACHTWOORD})
    client.post("/uitloggen/")
    klok.verder(30)  # een volgende app-code; elke code werkt maar één keer
    return antwoord.context["codes"]


@pytest.mark.eis("FR-ACC-08", "SEC-AUT-04")
def test_aanzetten_pas_na_een_goede_code_met_eenmalig_getoonde_herstelcodes(client):
    maak()
    inloggen(client)
    pagina = client.get("/account/tweestap/").content.decode()
    apparaat = TOTPDevice.objects.get()
    assert '<svg class="qr"' in pagina and "<path d=" in pagina
    assert not apparaat.confirmed
    fout = client.post("/account/tweestap/", {"code": "abcdef", "wachtwoord": WACHTWOORD})
    assert "Deze code klopt niet" in fout.content.decode()
    # Een goede code zonder het wachtwoord zet het niet aan (ASVS V7.5.1, #152).
    fout = client.post("/account/tweestap/", {"code": code(apparaat), "wachtwoord": FOUT})
    assert "Dit wachtwoord klopt niet" in fout.content.decode()
    assert not TOTPDevice.objects.get().confirmed and not Herstelcode.objects.exists()
    assert not Uitgaand.objects.exists()

    antwoord = client.post("/account/tweestap/", {"code": code(apparaat), "wachtwoord": WACHTWOORD})
    codes = antwoord.context["codes"]
    assert TOTPDevice.objects.get().confirmed
    assert Uitgaand.objects.get().sjabloon == "tweestap_gewijzigd"
    assert len(codes) == len(set(codes)) == 10
    # 112 bits per code (ASVS V6.5.2, #152): 28 hexadecimale tekens.
    assert all(len(c.replace("-", "")) == 28 for c in codes)
    # Alleen de hash staat in de database; daarna toont de pagina de codes niet meer.
    opgeslagen = set(Herstelcode.objects.values_list("code_hash", flat=True))
    assert len(opgeslagen) == 10 and not {c.replace("-", "") for c in codes} & opgeslagen
    assert codes[0] not in client.get("/account/tweestap/").content.decode()


@pytest.mark.eis("FR-ACC-08")
def test_knop_opent_de_authenticator_app_met_dezelfde_sleutel_als_de_qr_code(client):
    maak()
    inloggen(client)
    pagina = client.get("/account/tweestap/").content.decode()
    link = escape(TOTPDevice.objects.get().config_url)
    assert link.startswith("otpauth://totp/") and f'href="{link}"' in pagina
    assert "Open in je authenticator-app" in pagina


def test_tweestap_alleen_ingelogd(client):
    assert client.get("/account/tweestap/")["Location"].startswith("/inloggen/")


@pytest.mark.eis("FR-ACC-08")
def test_zonder_code_niet_ingelogd_en_met_code_wel(client, klok):
    gebruiker = maak()
    zet_aan(client, klok)
    antwoord = inloggen(client, blijven="on", next="/voorbeeld")
    assert antwoord["Location"] == "/inloggen/code/"
    assert "_auth_user_id" not in client.session
    assert client.get("/pad/")["Location"].startswith("/inloggen/")

    apparaat = TOTPDevice.objects.get(user=gebruiker)
    antwoord = client.post("/inloggen/code/", {"code": code(apparaat)})
    assert antwoord["Location"] == "/voorbeeld"
    assert antwoord.cookies["sessionid"]["max-age"] == 14 * 24 * 3600
    assert client.get("/pad/").status_code == 200
    assert "half_ingelogd" not in client.session


@pytest.mark.eis("FR-ACC-08", "SEC-AUT-04")
def test_herstelcode_werkt_een_keer(client, klok):
    maak()
    codes = zet_aan(client, klok)
    inloggen(client)
    assert client.post("/inloggen/code/", {"code": codes[0].upper()})["Location"] == "/pad/"
    client.post("/uitloggen/")
    inloggen(client)
    antwoord = client.post("/inloggen/code/", {"code": codes[0]})
    assert antwoord.status_code == 200 and "Deze code klopt niet" in antwoord.content.decode()
    assert "_auth_user_id" not in client.session
    assert client.post("/inloggen/code/", {"code": codes[1]})["Location"] == "/pad/"


@pytest.mark.eis("FR-ACC-08", "SEC-AUT-03")
def test_foute_codes_worden_afgeremd(client, klok):
    gebruiker = maak()
    zet_aan(client, klok)
    for _ in range(5):
        inloggen(client)  # het goede wachtwoord wist de telling niet
        client.post("/inloggen/code/", {"code": FOUT[:16]})
        klok.verder(120)
    klok.nu -= 120
    inloggen(client)
    antwoord = client.post(
        "/inloggen/code/", {"code": code(TOTPDevice.objects.get(user=gebruiker))}
    )
    assert antwoord.status_code == 429 and "_auth_user_id" not in client.session
    klok.verder(120)
    assert (
        client.post("/inloggen/code/", {"code": code(TOTPDevice.objects.get())}).status_code == 302
    )


@pytest.mark.eis("FR-ACC-08")
def test_halve_inlog_verloopt_na_5_minuten(client, klok):
    gebruiker = maak()
    zet_aan(client, klok)
    inloggen(client)
    klok.verder(5 * 60 + 1)
    antwoord = client.post(
        "/inloggen/code/", {"code": code(TOTPDevice.objects.get(user=gebruiker))}
    )
    assert antwoord["Location"] == "/inloggen/?verlopen"
    assert "_auth_user_id" not in client.session and "half_ingelogd" not in client.session
    assert "duurde te lang" in client.get("/inloggen/?verlopen").content.decode()
    assert client.get("/inloggen/code/")["Location"] == "/inloggen/?verlopen"


@pytest.mark.eis("FR-ACC-08", "SEC-AUT-08")
def test_uitzetten_alleen_met_het_goede_wachtwoord_en_een_code(client, klok):
    gebruiker = maak()
    codes = zet_aan(client, klok)
    inloggen(client)
    client.post("/inloggen/code/", {"code": code(TOTPDevice.objects.get(user=gebruiker))})
    Uitgaand.objects.all().delete()
    antwoord = client.post("/account/tweestap/uit/", {"wachtwoord": FOUT, "code": codes[0]})
    assert "Dit wachtwoord klopt niet" in antwoord.content.decode()
    # Het wachtwoord alleen is niet genoeg (#152, review #55 M3).
    antwoord = client.post("/account/tweestap/uit/", {"wachtwoord": WACHTWOORD, "code": "123456"})
    assert "Deze code klopt niet" in antwoord.content.decode()
    assert TOTPDevice.objects.exists() and Herstelcode.objects.exists()
    assert not Uitgaand.objects.exists()

    gegevens = {"wachtwoord": WACHTWOORD, "code": codes[0]}  # een herstelcode mag ook
    antwoord = client.post("/account/tweestap/uit/", gegevens)
    assert antwoord["Location"] == "/account/tweestap/?uit"
    assert not TOTPDevice.objects.filter(confirmed=True).exists()
    assert not Herstelcode.objects.exists()
    assert Uitgaand.objects.get().sjabloon == "tweestap_gewijzigd"
    client.post("/uitloggen/")
    assert inloggen(client)["Location"] == "/pad/"


@pytest.mark.eis("FR-ACC-09")
def test_herinnering_voor_leraar_zonder_tweestap(client, klok):
    maak(LOES, rol="leraar")
    inloggen(client, email=LOES)
    assert "Tweestapsverificatie staat uit" in client.get("/pad/").content.decode()
    client.post("/uitloggen/")
    zet_aan(client, klok, email=LOES)
    inloggen(client, email=LOES)
    client.post("/inloggen/code/", {"code": code(TOTPDevice.objects.get())})
    assert "Tweestapsverificatie staat uit" not in client.get("/pad/").content.decode()


@pytest.mark.eis("FR-ACC-08", "SEC-AUT-03")
def test_foute_wachtwoorden_bij_uitzetten_worden_afgeremd(client, klok):
    gebruiker = maak()
    zet_aan(client, klok)
    inloggen(client)
    client.post("/inloggen/code/", {"code": code(TOTPDevice.objects.get(user=gebruiker))})
    for _ in range(5):
        client.post("/account/tweestap/uit/", {"wachtwoord": FOUT, "code": "123456"})
    antwoord = client.post("/account/tweestap/uit/", {"wachtwoord": WACHTWOORD, "code": "1"})
    assert antwoord.status_code == 429 and TOTPDevice.objects.exists()


@pytest.mark.eis("FR-ACC-09")
def test_geen_herinnering_voor_student(client):
    maak()
    inloggen(client)
    assert "Tweestapsverificatie staat uit" not in client.get("/pad/").content.decode()
