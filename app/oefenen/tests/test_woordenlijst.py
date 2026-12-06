"""De woordenlijst en de leerkaarten (FR-WRD-01, FR-WRD-02)."""

import pytest
from django.test import Client

from accounts.tests.test_inloggen import inloggen
from inhoud.models import Woord
from kern.tests.toegang import A
from leerpad.tests.hulp import kort
from oefenen.models import Leerkaart

pytestmark = pytest.mark.django_db


@pytest.fixture
def woorden(db) -> dict[str, Woord]:
    return {
        "sri": Woord.objects.create(woord="Śrī", devanagari="श्री", betekenis="eerbiedig, *heilig*"),
        "hanuman": Woord.objects.create(woord="Hanumāna", betekenis="met de kaak"),
        "rama": Woord.objects.create(woord="Rāma", betekenis="de held"),
    }


@pytest.mark.eis("FR-WRD-01")
def test_woordenlijst_toont_alle_woorden_met_devanagari_en_betekenis(client_a, woorden):
    html = kort(client_a.get("/woordenlijst/"))
    assert all(w.woord in html for w in woorden.values())
    assert '<span lang="hi">श्री</span>' in html and "eerbiedig, <em>heilig</em>" in html


@pytest.mark.eis("FR-WRD-01")
@pytest.mark.parametrize(
    ("q", "gevonden"),
    [("Rāma", "rama"), ("KAAK", "hanuman"), ("sri", "sri"), ("hanumana", "hanuman")],
)
def test_zoeken_op_woord_of_betekenis_ook_zonder_accenten(client_a, woorden, q, gevonden):
    html = kort(client_a.get("/woordenlijst/", {"q": q}))
    assert f'1 woord gevonden voor "{q}"' in html.replace("&quot;", '"')
    assert [w for k, w in woorden.items() if w.woord in html] == [woorden[gevonden]]


@pytest.mark.eis("FR-WRD-01")
def test_zoeken_zonder_resultaat_geeft_een_vriendelijke_tekst(client_a, woorden):
    html = kort(client_a.get("/woordenlijst/", {"q": "xyz"}))
    assert "Geen woord gevonden." in html and "Hanumāna" not in html


@pytest.mark.eis("FR-WRD-02")
def test_status_van_een_leerkaart_blijft_bewaard_na_opnieuw_inloggen(client, student_a, woorden):
    inloggen(client, A)
    eerste = Woord.objects.first()
    html = kort(client.get("/woordenlijst/kaarten/"))
    assert "Je kent 0 van 3 woorden." in html
    assert f'<h2 id="kaart-woord" class="leerkaart__woord" lang="sa-Latn">{eerste}</h2>' in html
    assert "<summary>Toon de betekenis</summary>" in html
    antwoord = client.post("/woordenlijst/kaarten/", {"woord": eerste.pk, "status": "ken_ik"})
    assert antwoord["Location"] == "/woordenlijst/kaarten/"
    client.post("/uitloggen/")
    inloggen(client, A)
    html = kort(client.get("/woordenlijst/kaarten/"))
    assert "Je kent 1 van 3 woorden." in html
    assert f">{eerste}</h2>" not in html  # wat je kent, komt achteraan
    assert Leerkaart.objects.get(gebruiker=student_a).status == Leerkaart.Status.KEN_IK


@pytest.mark.eis("FR-WRD-02")
def test_eerst_nieuwe_woorden_dan_nog_oefenen_dan_ken_ik(client_a, woorden):
    def kaart() -> str:
        html = kort(client_a.get("/woordenlijst/kaarten/"))
        return next(w.woord for w in woorden.values() if f">{w.woord}</h2>" in html)

    def zet(sleutel: str, status: str) -> None:
        client_a.post("/woordenlijst/kaarten/", {"woord": woorden[sleutel].pk, "status": status})

    zet("sri", "ken_ik")
    zet("hanuman", "oefenen")
    assert kaart() == "Rāma"  # nog nooit gezien
    zet("rama", "oefenen")
    assert kaart() == "Hanumāna"  # het langst geleden op "nog oefenen" gezet
    zet("hanuman", "ken_ik")
    zet("rama", "ken_ik")
    html = kort(client_a.get("/woordenlijst/kaarten/"))
    assert "Je kent alle woorden." in html and "Je kent 3 van 3 woorden." in html


@pytest.mark.eis("FR-WRD-02", "SEC-TOE-02")
def test_student_b_ziet_de_leerkaarten_van_a_niet(client_a, client_b, woorden):
    client_a.post("/woordenlijst/kaarten/", {"woord": woorden["sri"].pk, "status": "ken_ik"})
    assert "Je kent 0 van 3 woorden." in kort(client_b.get("/woordenlijst/kaarten/"))


def test_leerkaart_met_onjuiste_gegevens(client_a, woorden):
    adres = "/woordenlijst/kaarten/"
    assert client_a.post(adres, {"woord": woorden["sri"].pk, "status": "x"}).status_code == 400
    assert client_a.post(adres, {"woord": "abc", "status": "ken_ik"}).status_code == 400
    assert client_a.post(adres, {"woord": 999999, "status": "ken_ik"}).status_code == 404
    assert not Leerkaart.objects.exists()


def test_woordenlijst_en_kaarten_alleen_ingelogd(client):
    for adres in ("/woordenlijst/", "/woordenlijst/kaarten/"):
        assert client.get(adres)["Location"].startswith("/inloggen/")


def test_leerkaart_vraagt_een_csrf_token(student_a, woorden):
    client = Client(enforce_csrf_checks=True)
    client.force_login(student_a)
    antwoord = client.post(
        "/woordenlijst/kaarten/", {"woord": woorden["sri"].pk, "status": "ken_ik"}
    )
    assert antwoord.status_code == 403
    assert not Leerkaart.objects.exists()


def test_link_naar_de_woordenlijst_op_mijn_pad(client_a):
    assert 'href="/woordenlijst/"' in kort(client_a.get("/pad/"))
