"""Oefenen per station: vragen met uitleg, score, opnieuw oefenen (FR-OEF-01 t/m 03)."""

import pytest
from django.test import Client

from inhoud.models import Oefenvraag
from leerpad.tests.hulp import kort
from oefenen.models import Poging, Resultaat

pytestmark = pytest.mark.django_db
ADRES = "/oefenen/station/1/"


def maak_vragen(station: int = 1, aantal: int = 3) -> list[Oefenvraag]:
    return [
        Oefenvraag.objects.create(
            station=station,
            nummer=n,
            vraag=f"Vraag {n} over *Rama*?",
            opties=[f"optie {n}a", f"optie {n}b", f"optie {n}c"],
            juist=n % 3,
            uitleg=f"Uitleg bij **vraag {n}**.",
        )
        for n in range(1, aantal + 1)
    ]


def doorloop(client: Client, vragen: list[Oefenvraag], goed: int) -> None:
    """Eén poging: de eerste `goed` vragen juist, de rest fout."""
    client.post(ADRES, {"begin": "1"})
    for i, vraag in enumerate(vragen):
        gekozen = vraag.juist if i < goed else (vraag.juist + 1) % 3
        antwoord = client.post(ADRES, {"vraag": vraag.pk, "gekozen": gekozen})
        assert antwoord["Location"] == f"{ADRES}?uitleg"


@pytest.mark.eis("FR-OEF-01")
def test_vragen_een_voor_een_met_uitleg_na_elk_antwoord(client_a):
    vragen = maak_vragen()
    html = kort(client_a.get(ADRES))
    assert "Dit station heeft 3 vragen." in html and "Begin met oefenen" in html
    assert client_a.post(ADRES, {"begin": "1"})["Location"] == ADRES
    html = kort(client_a.get(ADRES))
    assert "Vraag 1 van 3" in html and "Vraag 1 over <em>Rama</em>?" in html
    assert html.count('type="radio" name="gekozen"') == 3
    client_a.post(ADRES, {"vraag": vragen[0].pk, "gekozen": vragen[0].juist})
    html = kort(client_a.get(f"{ADRES}?uitleg"))
    assert "Goed" in html and "Uitleg bij <strong>vraag 1</strong>." in html
    assert "Volgende vraag" in html and "Het goede antwoord" not in html
    assert "Vraag 2 van 3" in kort(client_a.get(ADRES))
    client_a.post(ADRES, {"vraag": vragen[1].pk, "gekozen": 0})  # juist is 2
    html = kort(client_a.get(f"{ADRES}?uitleg"))
    assert "Niet goed" in html and "Uitleg bij <strong>vraag 2</strong>." in html
    assert "Jouw antwoord</dt> <dd> optie 2a" in html
    assert "Het goede antwoord</dt> <dd> optie 2c" in html


@pytest.mark.eis("FR-OEF-02")
def test_score_klopt_met_de_antwoorden_en_staat_op_de_stationspagina(client_a, student_a):
    vragen = maak_vragen()
    assert "Oefen dit station" in kort(client_a.get("/pad/station/1/"))
    doorloop(client_a, vragen, goed=2)
    assert "Bekijk je score" in kort(client_a.get(f"{ADRES}?uitleg"))
    poging = Poging.objects.get(gebruiker=student_a)
    assert poging.afgerond
    assert [r.goed for r in poging.resultaten.all()] == [True, True, False]
    for adres in (ADRES, "/pad/station/1/"):
        html = kort(client_a.get(adres))
        assert html.count("2 van 3 goed") == 2, adres  # laatste en beste
    assert "Opnieuw oefenen" in kort(client_a.get(ADRES))


@pytest.mark.eis("FR-OEF-03")
def test_beste_en_laatste_score_na_twee_pogingen(client_a):
    vragen = maak_vragen()
    doorloop(client_a, vragen, goed=3)
    doorloop(client_a, vragen, goed=1)
    html = kort(client_a.get(ADRES))
    assert "Laatste score</dt> <dd> 1 van 3 goed" in html
    assert "Beste score</dt> <dd> 3 van 3 goed" in html


@pytest.mark.eis("FR-OEF-02", "SEC-TOE-02")
def test_student_b_ziet_de_score_van_a_niet(client_a, client_b, student_a):
    vragen = maak_vragen()
    doorloop(client_a, vragen, goed=3)
    for adres in (ADRES, "/pad/station/1/"):
        assert "van 3 goed" not in kort(client_b.get(adres))
    # Zonder eigen poging telt een antwoord van B niet, ook niet in de poging van A.
    assert client_b.post(ADRES, {"vraag": vragen[0].pk, "gekozen": 0})["Location"] == ADRES
    assert Resultaat.objects.exclude(gebruiker=student_a).count() == 0


def test_geen_keuze_of_een_onbekende_optie_geeft_een_melding(client_a):
    vraag = maak_vragen(aantal=1)[0]
    client_a.post(ADRES, {"begin": "1"})
    for gekozen in ("", "3", "x"):
        html = kort(client_a.post(ADRES, {"vraag": vraag.pk, "gekozen": gekozen}))
        assert 'role="alert">Kies een antwoord.' in html
    assert not Resultaat.objects.exists()


def test_dubbel_verstuurd_antwoord_telt_een_keer(client_a):
    vragen = maak_vragen(aantal=2)
    client_a.post(ADRES, {"begin": "1"})
    client_a.post(ADRES, {"vraag": vragen[0].pk, "gekozen": 0})
    assert client_a.post(ADRES, {"vraag": vragen[0].pk, "gekozen": 1})["Location"] == ADRES
    assert Resultaat.objects.get().gekozen == 0


def test_onderbroken_poging_gaat_verder(client_a):
    vragen = maak_vragen()
    client_a.post(ADRES, {"begin": "1"})
    client_a.post(ADRES, {"vraag": vragen[0].pk, "gekozen": 0})
    client_a.post(ADRES, {"begin": "1"})
    assert Poging.objects.count() == 1
    assert "Vraag 2 van 3" in kort(client_a.get(ADRES))


def test_station_zonder_vragen_of_buiten_1_tot_6(client_a):
    maak_vragen(station=1)
    assert client_a.get("/oefenen/station/7/").status_code == 404
    assert client_a.get("/oefenen/station/0/").status_code == 404
    assert "nog geen oefenvragen" in kort(client_a.get("/oefenen/station/2/"))
    client_a.post("/oefenen/station/2/", {"begin": "1"})
    assert not Poging.objects.exists()
    assert "Oefen dit station" not in kort(client_a.get("/pad/station/2/"))


def test_oefenen_alleen_ingelogd(client):
    assert client.get(ADRES)["Location"].startswith("/inloggen/")


def test_oefenen_vraagt_een_csrf_token(student_a):
    maak_vragen()
    client = Client(enforce_csrf_checks=True)
    client.force_login(student_a)
    assert client.post(ADRES, {"begin": "1"}).status_code == 403
    assert not Poging.objects.exists()
