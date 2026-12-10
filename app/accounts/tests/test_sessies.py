"""Ingelogde apparaten bekijken en uitloggen: door de student zelf, na tweestap en door de
beheerder (ASVS V7.4.3, V7.4.5, V7.5.2, #155)."""

import pytest
from django.conf import settings
from django.test import Client
from django_otp.plugins.otp_totp.models import TOTPDevice

from accounts import sessies
from accounts.tests.test_inloggen import WACHTWOORD, inloggen
from accounts.tests.test_tweestap import code
from begeleiding.tests.test_begeleiding import _leraar
from kern.beveiliging import Soort
from kern.models import Beveiligingslog
from kern.tests.toegang import A, B

FIREFOX = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0"
IPHONE = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1"
)
EDGE = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0"
)


def apparaat(email: str, user_agent: str) -> Client:
    client = Client(HTTP_USER_AGENT=user_agent)
    assert inloggen(client, email).status_code == 302
    return client


def ingelogd(client: Client) -> bool:
    return client.get("/pad/").status_code == 200


def test_apparaat_heet_naar_browser_en_systeem():
    assert sessies.apparaat(FIREFOX) == "Firefox op Windows"
    assert sessies.apparaat(IPHONE) == "Safari op iPhone"
    assert sessies.apparaat(EDGE) == "Edge op Windows"
    assert sessies.apparaat("") == "Browser"


@pytest.mark.eis("SEC-SES-07")
def test_mijn_account_toont_apparaten_en_logt_er_een_uit(student_a, student_b):
    computer, telefoon = apparaat(A, FIREFOX), apparaat(A, IPHONE)
    ander = apparaat(B, IPHONE)
    pagina = computer.get("/account/").content.decode()
    assert "Firefox op Windows" in pagina and "Safari op iPhone" in pagina
    assert "(dit apparaat)" in pagina
    # Het cookie zelf staat nergens in de pagina, alleen een hash ervan.
    assert computer.cookies[settings.SESSION_COOKIE_NAME].value not in pagina

    # Een sessie van een ander account is van hieruit niet te raken.
    van_b = sessies.overzicht(student_b.pk, None)[0]["kenmerk"]
    computer.post("/account/", {"onderdeel": "sessie", "sessie": van_b})
    assert ingelogd(ander)

    rij = next(r for r in sessies.overzicht(student_a.pk, None) if "iPhone" in r["apparaat"])
    antwoord = computer.post("/account/", {"onderdeel": "sessie", "sessie": rij["kenmerk"]})
    assert antwoord["Location"] == "/account/?sessie#sessies"
    assert not ingelogd(telefoon)
    assert ingelogd(computer) and ingelogd(ander)
    log = Beveiligingslog.objects.filter(gebeurtenis=Soort.SESSIES_BEEINDIGD, extra__aantal=1)
    assert log.filter(gebruiker_id=student_a.pk).exists()


@pytest.mark.eis("SEC-SES-07")
def test_uitloggen_op_alle_andere_apparaten(student_a):
    computer, telefoon, tablet = (apparaat(A, ua) for ua in (FIREFOX, IPHONE, EDGE))
    computer.post("/account/", {"onderdeel": "sessie", "sessie": "andere"})
    assert ingelogd(computer)
    assert not ingelogd(telefoon) and not ingelogd(tablet)
    assert len(sessies.overzicht(student_a.pk, None)) == 1


@pytest.mark.eis("SEC-SES-07", "FR-ACC-08")
def test_tweestap_wijzigen_logt_andere_apparaten_alleen_met_vinkje_uit(student_a, klok):
    computer, telefoon = apparaat(A, FIREFOX), apparaat(A, IPHONE)
    pagina = computer.get("/account/tweestap/").content.decode()
    assert 'name="andere_uitloggen"' in pagina and "checked" in pagina
    app = TOTPDevice.objects.get(user=student_a)
    gegevens = {"code": code(app), "wachtwoord": WACHTWOORD, "andere_uitloggen": "on"}
    computer.post("/account/tweestap/", gegevens)
    assert ingelogd(computer) and not ingelogd(telefoon)

    klok.verder(30)
    telefoon = apparaat(A, IPHONE)
    assert telefoon.post("/inloggen/code/", {"code": code(app)}).status_code == 302
    klok.verder(30)
    computer.post("/account/tweestap/uit/", {"code": code(app), "wachtwoord": WACHTWOORD})
    assert not TOTPDevice.objects.filter(user=student_a).exists()
    assert ingelogd(telefoon)  # zonder vinkje blijft het andere apparaat ingelogd


@pytest.mark.eis("SEC-SES-07")
def test_beheerder_logt_een_student_of_iedereen_uit_zonder_blokkeren(
    client_leraar, student_a, student_b
):
    a, b = apparaat(A, FIREFOX), apparaat(B, IPHONE)
    pagina = client_leraar.get(f"/leraar/student/{student_a.kenmerk}/").content.decode()
    assert "Uitloggen op alle apparaten" in pagina

    client_leraar.post(f"/leraar/student/{student_a.kenmerk}/uitloggen/")
    assert not ingelogd(a) and ingelogd(b)
    student_a.refresh_from_db()
    assert not student_a.geblokkeerd
    a = apparaat(A, FIREFOX)  # gewoon weer inloggen

    assert "Iedereen uitloggen" in client_leraar.get("/leraar/aanmeldingen/").content.decode()
    client_leraar.post("/leraar/uitloggen/")
    assert not ingelogd(a) and not ingelogd(b)
    assert client_leraar.get("/leraar/").status_code == 200  # de beheerder zelf niet
    log = Beveiligingslog.objects.filter(gebeurtenis=Soort.SESSIES_BEEINDIGD)
    assert log.filter(extra__via="iedereen", extra__aantal=2).exists()


@pytest.mark.eis("SEC-SES-07", "SEC-TOE-02")
def test_gewone_leraar_kan_niemand_uitloggen(student_a):
    _, rama = _leraar("rama@voorbeeld.test", "Rama")
    a = apparaat(A, FIREFOX)
    assert rama.post("/leraar/uitloggen/").status_code == 404
    assert rama.post(f"/leraar/student/{student_a.kenmerk}/uitloggen/").status_code == 404
    assert "Iedereen uitloggen" not in rama.get("/leraar/aanmeldingen/").content.decode()
    assert ingelogd(a)
