"""Mijn pad en de stations (FR-PAD-01/02/04/05, ADR 0034)."""

from datetime import UTC, datetime
from io import StringIO

import pytest
from django.core.management import call_command

from accounts.tests.test_inloggen import inloggen
from inhoud.models import Vers
from kern.tests.toegang import A
from leerpad.tests.hulp import kort
from leerpad.views import STATIONS, vers_van_de_dag

pytestmark = pytest.mark.django_db


@pytest.mark.eis("FR-PAD-01")
def test_stations_tonen_hoeveel_verzen_afgerond_zijn(client_a, client_b, verzen):
    client_a.post("/vers/D1/afgerond/")
    client_a.post("/vers/D2/afgerond/")
    html = kort(client_a.get("/pad/"))
    assert html.count('class="station station--afgerond"') == 1
    assert "2 van 2 verzen afgerond" in html
    assert "0 van 1 verzen afgerond" in html  # station 2
    # Student B ziet zijn eigen voortgang, niet die van A (SEC-TOE-02).
    assert "0 van 2 verzen afgerond" in kort(client_b.get("/pad/"))


@pytest.mark.eis("FR-PAD-01")
def test_huidig_station_is_dat_van_het_laatst_geopende_vers(client_a, verzen):
    html = kort(client_a.get("/pad/"))
    assert 'class="station station--huidig" href="/pad/station/1/"' in html
    client_a.get("/vers/6/")
    html = kort(client_a.get("/pad/"))
    assert 'class="station station--huidig" href="/pad/station/2/"' in html
    assert html.count("<progress") == 1


@pytest.mark.eis("FR-PAD-02")
def test_stationsindeling_volgens_adr_0034(client_a):
    call_command("importeer_inhoud", stdout=StringIO())
    verwacht = {
        1: ["D1", "D2", *map(str, range(1, 6))],
        2: [str(n) for n in range(6, 11)],
        3: [str(n) for n in range(11, 16)],
        4: [str(n) for n in range(16, 21)],
        5: [str(n) for n in range(21, 31)],
        6: [*map(str, range(31, 41)), "SD"],
    }
    for nummer, codes in verwacht.items():
        assert list(Vers.objects.filter(station=nummer).values_list("code", flat=True)) == codes
        html = kort(client_a.get(f"/pad/station/{nummer}/"))
        assert all(f'href="/vers/{code}/"' in html for code in codes)
    pad = kort(client_a.get("/pad/"))
    assert all(str(thema).replace("'", "&#x27;") in pad for thema in STATIONS.values())


@pytest.mark.eis("FR-PAD-04")
def test_vers_van_de_dag_wisselt_om_middernacht_nederlandse_tijd(verzen):
    ochtend = vers_van_de_dag(datetime(2026, 12, 6, 8, 0, tzinfo=UTC))
    voor_middernacht = vers_van_de_dag(datetime(2026, 12, 6, 22, 59, tzinfo=UTC))  # 23:59 in NL
    na_middernacht = vers_van_de_dag(datetime(2026, 12, 6, 23, 0, tzinfo=UTC))  # 00:00 in NL
    assert ochtend == voor_middernacht == vers_van_de_dag(datetime(2026, 12, 6, 8, 0, tzinfo=UTC))
    assert na_middernacht != voor_middernacht
    # Vier dagen achter elkaar vier verschillende verzen, voor iedereen dezelfde.
    dagen = {vers_van_de_dag(datetime(2026, 12, d, 12, tzinfo=UTC)) for d in range(6, 10)}
    assert len(dagen) == 4


@pytest.mark.eis("FR-PAD-04")
def test_vers_van_de_dag_staat_op_mijn_pad(client_a, client_b, verzen):
    adres = f'href="/vers/{vers_van_de_dag().code}/"'
    assert adres in kort(client_a.get("/pad/"))
    assert adres in kort(client_b.get("/pad/"))


@pytest.mark.eis("FR-PAD-05")
def test_verder_waar_je_was_na_opnieuw_inloggen(client, student_a, verzen):
    inloggen(client, A)
    assert 'tegel--verder" href="/vers/D1/"' in kort(client.get("/pad/"))  # nog niets
    client.get("/vers/6/laag/verhaal/")
    client.post("/uitloggen/")
    inloggen(client, A)
    assert 'tegel--verder" href="/vers/6/"' in kort(client.get("/pad/"))


def test_stationspagina_toont_per_vers_afgerond(client_a, verzen):
    client_a.post("/vers/D2/afgerond/")
    html = kort(client_a.get("/pad/station/1/"))
    assert html.count("Nog niet afgerond") == 1 and html.count("badge--actief") == 1
    assert client_a.get("/pad/station/7/").status_code == 404


def test_pad_en_station_alleen_ingelogd(client):
    for adres in ("/pad/", "/pad/station/1/"):
        assert client.get(adres)["Location"].startswith("/inloggen/")


def test_onderste_navigatie_met_pad_actief(client_a, verzen):
    html = kort(client_a.get("/pad/"))
    assert '<a href="/pad/" aria-current="page">' in html
    assert 'href="/account/"' in html
