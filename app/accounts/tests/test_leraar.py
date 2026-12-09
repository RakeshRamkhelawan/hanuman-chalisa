"""Compenserende maatregelen voor het leraarsaccount (ADR 0023): lang wachtwoord en een mail bij
een nieuw apparaat (FR-ACC-11, SEC-AUT-09, SEC-AUT-10)."""

import hashlib
import secrets
from io import StringIO

import pytest
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import Client

from accounts.apparaat import cookienaam, soort
from accounts.forms import NieuwWachtwoordFormulier
from accounts.models import BekendApparaat, Gebruiker
from accounts.tests.test_inloggen import WACHTWOORD, inloggen, maak
from meldingen.models import Uitgaand

pytestmark = pytest.mark.django_db
LERAAR = "loes@voorbeeld.test"
FIREFOX = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0"


def wachtwoord(lengte: int) -> str:
    return secrets.token_urlsafe(lengte)[:lengte]


@pytest.mark.eis("SEC-AUT-09")
def test_leraar_heeft_minstens_16_tekens_nodig_student_12():
    maak(LERAAR, rol="leraar")
    leraar, student = Gebruiker.objects.get(email=LERAAR), maak()
    with pytest.raises(ValidationError, match="leraarsaccount.*minstens 16 tekens"):
        validate_password(wachtwoord(15), leraar)
    validate_password(wachtwoord(16), leraar)
    validate_password(wachtwoord(12), student)
    validate_password(wachtwoord(12))  # bij aanmelden is nog niemand leraar


@pytest.mark.eis("SEC-AUT-09")
def test_zet_rol_waarschuwt_voor_het_lange_wachtwoord_van_de_leraar():
    maak()
    uit = StringIO()
    call_command("zet_rol", "student@voorbeeld.test", "leraar", stdout=uit)
    assert "minstens 16 tekens" in uit.getvalue()
    uit = StringIO()
    call_command("zet_rol", "student@voorbeeld.test", "student", stdout=uit)
    assert "16 tekens" not in uit.getvalue()


def mails() -> list[Uitgaand]:
    return list(Uitgaand.objects.filter(sjabloon="nieuw_apparaat"))


@pytest.mark.eis("FR-ACC-11", "SEC-AUT-10")
def test_mail_bij_eerste_inlog_vanaf_een_nieuw_apparaat(client):
    maak(LERAAR, rol="leraar")
    gegevens = {"email": LERAAR, "wachtwoord": WACHTWOORD}
    antwoord = client.post("/inloggen/", gegevens, HTTP_USER_AGENT=FIREFOX)
    assert antwoord.status_code == 302
    [mail] = mails()
    assert mail.aan == LERAAR
    assert "Firefox op Windows" in mail.tekst
    assert "http://testserver/wachtwoord/vergeten/" in mail.tekst

    cookie = antwoord.cookies[cookienaam()]
    assert cookie["httponly"] and cookie["samesite"] == "Lax" and cookie["max-age"]
    # Alleen de hash staat in de database, het kenmerk zelf niet.
    [apparaat] = BekendApparaat.objects.all()
    assert apparaat.kenmerk_hash == hashlib.sha256(cookie.value.encode()).hexdigest()
    assert cookie.value not in apparaat.kenmerk_hash


@pytest.mark.eis("FR-ACC-11", "SEC-AUT-10")
def test_geen_tweede_mail_met_dezelfde_cookie_wel_vanaf_een_andere_browser(client):
    maak(LERAAR, rol="leraar")
    inloggen(client, LERAAR)
    client.post("/uitloggen/")
    inloggen(client, LERAAR)
    assert len(mails()) == 1
    inloggen(Client(), LERAAR)
    assert len(mails()) == 2
    assert BekendApparaat.objects.count() == 2


@pytest.mark.eis("FR-ACC-11")
def test_geen_mail_en_geen_apparaat_voor_een_student(client):
    maak()
    antwoord = inloggen(client)
    assert antwoord.status_code == 302
    assert mails() == [] and not BekendApparaat.objects.exists()
    assert cookienaam() not in antwoord.cookies


@pytest.mark.eis("FR-ACC-11")
def test_cookie_alleen_via_https_als_de_sessiecookie_dat_ook_is(client, settings):
    settings.SESSION_COOKIE_SECURE = True
    maak(LERAAR, rol="leraar")
    cookie = inloggen(client, LERAAR).cookies["__Host-apparaat"]  # ASVS V3.3.1/V3.3.3 (#152)
    assert cookie["secure"] and cookie["path"] == "/" and not cookie["domain"]
    client.cookies["__Host-apparaat"] = cookie.value
    client.post("/uitloggen/")
    inloggen(client, LERAAR)
    assert len(mails()) == 1  # met het voorvoegsel herkend: geen tweede mail


@pytest.mark.parametrize(
    ("user_agent", "verwacht"),
    [
        (FIREFOX, "Firefox op Windows"),
        (
            "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 "
            "(KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1",
            "Safari op iPhone",
        ),
        (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like "
            "Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0",
            "Edge op Mac",
        ),
        (
            "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Mobile Safari/537.36",
            "Chrome op Android",
        ),
        ("curl/8.5", "onbekende browser"),
        ("", "onbekende browser"),
    ],
)
def test_soort_browser_en_apparaat_uit_de_user_agent(user_agent, verwacht):
    assert soort(user_agent) == verwacht


@pytest.mark.eis("SEC-AUT-09")
def test_hulptekst_noemt_16_tekens_voor_de_leraar():
    leraar = maak("loes@voorbeeld.test", rol="leraar")
    leraar.refresh_from_db()
    assert "16 tekens" in str(NieuwWachtwoordFormulier(leraar).fields["wachtwoord"].help_text)
    assert "12 tekens" in str(NieuwWachtwoordFormulier(maak()).fields["wachtwoord"].help_text)
