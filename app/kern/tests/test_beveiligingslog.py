"""Beveiligingslog: welke gebeurtenissen, wat erin staat en wat niet (SEC-LOG-01/02, #30)."""

import json
import secrets
import time
from datetime import timedelta

import pytest
from django.core.management import call_command
from django.http import Http404
from django.test import Client
from django_otp.plugins.otp_totp.models import TOTPDevice

from accounts.models import Token
from accounts.tests.conftest import Klok
from accounts.tests.test_herstel import link_uit_mail
from accounts.tests.test_inloggen import FOUT, WACHTWOORD, inloggen, maak
from accounts.tests.test_tweestap import code, zet_aan
from kern.models import Beveiligingslog
from kern.rechten import eigen_of_404
from kern.tests.test_beheer import bevestig

pytestmark = pytest.mark.django_db
Soort = Beveiligingslog.Soort
PUBLIEK = "8.8.8.8"
STUDENT = "student@voorbeeld.test"
PROEF = pytest.mark.urls("kern.tests.test_rechten")


@pytest.fixture
def klok(monkeypatch) -> Klok:
    klok = Klok()
    monkeypatch.setattr(time, "time", klok)
    return klok


def regels(soort: str) -> list[dict]:
    return list(
        Beveiligingslog.objects.filter(gebeurtenis=soort)
        .order_by("id")
        .values("gebruiker_id", "ip", "extra")
    )


@pytest.mark.eis("SEC-LOG-01", "SEC-LOG-02")
def test_inloggen_gelukt_met_kort_ip(client):
    sita = maak()
    inloggen(client, ip=PUBLIEK)
    assert regels(Soort.INLOGGEN_GELUKT) == [
        {"gebruiker_id": sita.pk, "ip": "8.8.8.0/24", "extra": {"waar": "inloggen"}}
    ]


@pytest.mark.eis("SEC-LOG-01")
def test_inloggen_mislukt_met_account_en_bij_onbekend_adres_zonder(client):
    sita = maak()
    inloggen(client, wachtwoord=FOUT)
    inloggen(client, email="onbekend@voorbeeld.test")
    assert [r["gebruiker_id"] for r in regels(Soort.INLOGGEN_MISLUKT)] == [sita.pk, None]
    assert not regels(Soort.INLOGGEN_GELUKT)


@pytest.mark.eis("SEC-LOG-01")
def test_blokkade_na_te_veel_foute_pogingen(client, klok):
    loes = maak("loes@voorbeeld.test", rol="beheerder")
    for _ in range(5):  # de leraar: na 5 fouten een uur geblokkeerd
        inloggen(client, email="loes@voorbeeld.test", wachtwoord=FOUT)
        klok.verder(60)  # voorbij de wachttijd, zodat elke poging telt
    assert len(regels(Soort.INLOGGEN_MISLUKT)) == 5
    assert regels(Soort.GEBLOKKEERD) == [
        {
            "gebruiker_id": loes.pk,
            "ip": "127.0.0.0/24",
            "extra": {"waar": "inloggen", "per": "account"},
        }
    ]


@pytest.mark.eis("SEC-LOG-01")
def test_tweestap_aan_foute_code_en_uit(client, klok):
    sita = maak()
    herstelcodes = zet_aan(client, klok)
    assert [r["gebruiker_id"] for r in regels(Soort.TWEESTAP_AAN)] == [sita.pk]

    inloggen(client)
    client.post("/inloggen/code/", {"code": "abcdef"})
    client.post("/inloggen/code/", {"code": "0000-0000-0000-0000"})  # foute herstelcode
    assert [r["gebruiker_id"] for r in regels(Soort.CODE_FOUT)] == [sita.pk, sita.pk]
    assert len(regels(Soort.INLOGGEN_GELUKT)) == 1  # alleen de inlog van zet_aan
    client.post("/inloggen/code/", {"code": herstelcodes[0]})
    assert len(regels(Soort.INLOGGEN_GELUKT)) == 2

    client.post("/account/tweestap/uit/", {"wachtwoord": WACHTWOORD, "code": herstelcodes[1]})
    assert [r["gebruiker_id"] for r in regels(Soort.TWEESTAP_UIT)] == [sita.pk]


@pytest.mark.eis("SEC-LOG-01")
def test_wachtwoord_gewijzigd_via_wachtwoord_vergeten(client):
    sita = maak()
    client.post("/wachtwoord/vergeten/", {"email": STUDENT})
    client.post(link_uit_mail(), {"wachtwoord": secrets.token_urlsafe(16)})
    assert regels(Soort.WACHTWOORD_GEWIJZIGD) == [
        {
            "gebruiker_id": sita.pk,
            "ip": "127.0.0.0/24",
            "extra": {"waar": "wachtwoord_nieuw", "via": "wachtwoord_vergeten"},
        }
    ]


@PROEF
@pytest.mark.eis("SEC-LOG-01")
def test_toegang_geweigerd_op_een_leraarspagina_alleen_voor_wie_ingelogd_is(
    client, client_a, client_leraar, student_a
):
    client.get("/proef/leraar/")
    client.get("/proef/zonder/")  # een view zonder regel: 404, maar geen regel in het log
    client_leraar.get("/proef/leraar/")
    assert not regels(Soort.TOEGANG_GEWEIGERD)
    assert client_a.get("/proef/leraar/").status_code == 404
    assert [r["gebruiker_id"] for r in regels(Soort.TOEGANG_GEWEIGERD)] == [student_a.pk]


@pytest.mark.eis("SEC-LOG-01")
def test_toegang_geweigerd_voor_het_object_van_een_ander(student_a, student_b):
    Token.maak(student_a, Token.Soort.HERSTELLEN, timedelta(hours=1))
    token = Token.objects.get()
    with pytest.raises(Http404):
        eigen_of_404(Token.objects.all(), student_b, pk=token.pk + 1)  # bestaat niet: geen regel
    assert not regels(Soort.TOEGANG_GEWEIGERD)
    with pytest.raises(Http404):
        eigen_of_404(Token.objects.all(), student_b, pk=token.pk)
    assert regels(Soort.TOEGANG_GEWEIGERD) == [
        {"gebruiker_id": student_b.pk, "ip": "", "extra": {"object": "accounts.Token"}}
    ]
    with pytest.raises(Http404):  # gezocht op e-mailadres: dat adres komt niet in het log
        eigen_of_404(Token.objects.all(), student_b.email, veld="gebruiker__email", pk=token.pk)
    assert student_b.email not in json.dumps(regels(Soort.TOEGANG_GEWEIGERD))


@pytest.mark.eis("SEC-LOG-01")
def test_toegang_geweigerd_op_het_beheerscherm_voor_iedereen_behalve_de_leraar(
    client, client_a, student_a, beheer_pad
):
    client.get("/bestaat-niet/")  # een onbekend adres buiten het beheerscherm: geen regel
    assert not regels(Soort.TOEGANG_GEWEIGERD)
    client.get(beheer_pad)
    client.get(f"{beheer_pad}login/")
    client_a.get(f"{beheer_pad}kern/beveiligingslog/")
    client_a.post(f"{beheer_pad}bevestigen/", {"wachtwoord": WACHTWOORD})
    assert [r["gebruiker_id"] for r in regels(Soort.TOEGANG_GEWEIGERD)] == [
        None,
        None,
        student_a.pk,
        student_a.pk,
    ]
    assert beheer_pad.strip("/") not in json.dumps(regels(Soort.TOEGANG_GEWEIGERD))


@pytest.mark.eis("SEC-LOG-01")
def test_rol_gewijzigd_via_zet_rol():
    sita = maak()
    call_command("zet_rol", STUDENT, "leraar")
    assert regels(Soort.ROL_GEWIJZIGD) == [
        {"gebruiker_id": sita.pk, "ip": "", "extra": {"van": "student", "naar": "leraar"}}
    ]


@pytest.mark.eis("SEC-LOG-02")
def test_geen_wachtwoord_e_mailadres_link_of_volledig_ip_in_het_log():
    client = Client(REMOTE_ADDR=PUBLIEK)
    nieuw = secrets.token_urlsafe(16)
    maak()
    inloggen(client, wachtwoord=FOUT, ip=PUBLIEK)
    inloggen(client, email="onbekend@voorbeeld.test", ip=PUBLIEK)
    client.post("/wachtwoord/vergeten/", {"email": STUDENT})
    link = link_uit_mail()
    client.post(link, {"wachtwoord": nieuw})
    inloggen(client, wachtwoord=nieuw, ip=PUBLIEK)
    client.get("/account/tweestap/")
    sleutel = TOTPDevice.objects.get().key
    client.post("/account/tweestap/", {"code": code(TOTPDevice.objects.get()), "wachtwoord": nieuw})
    assert Beveiligingslog.objects.count() >= 5

    alles = json.dumps(list(Beveiligingslog.objects.values()), default=str)
    verboden = [FOUT, nieuw, WACHTWOORD, STUDENT, "onbekend@", "@voorbeeld", sleutel, PUBLIEK]
    verboden.append(link.rstrip("/").rsplit("/", 1)[-1])  # het token uit de herstellink
    for tekst in verboden:
        assert tekst not in alles, tekst
    assert set(Beveiligingslog.objects.values_list("ip", flat=True)) == {"8.8.8.0/24"}


@pytest.mark.eis("SEC-LOG-01")
def test_beheerscherm_toont_het_log_alleen_lezen(client_leraar, beheer_pad):
    bevestig(client_leraar, beheer_pad)
    regel = Beveiligingslog.objects.get(gebeurtenis=Soort.INLOGGEN_GELUKT)
    lijst = client_leraar.get(f"{beheer_pad}kern/beveiligingslog/")
    assert lijst.status_code == 200 and "Inloggen gelukt" in lijst.content.decode()
    assert "kern/beveiligingslog/add/" not in lijst.content.decode()
    assert client_leraar.get(f"{beheer_pad}kern/beveiligingslog/add/").status_code == 403
    wijzig = f"{beheer_pad}kern/beveiligingslog/{regel.pk}/change/"
    assert client_leraar.post(wijzig, {"gebeurtenis": "rol_gewijzigd"}).status_code == 403
    verwijder = f"{beheer_pad}kern/beveiligingslog/{regel.pk}/delete/"
    assert client_leraar.post(verwijder, {"post": "yes"}).status_code == 403
    regel.refresh_from_db()
    assert regel.gebeurtenis == Soort.INLOGGEN_GELUKT
