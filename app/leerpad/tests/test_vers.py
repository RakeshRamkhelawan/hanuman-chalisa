"""Het versscherm met zes lagen en voortgang (FR-VRS-01 t/m 07)."""

import pytest
from django.test import Client

from accounts.tests.test_inloggen import inloggen
from inhoud.models import SOORTEN, Laag, Vers, Woord
from kern.tests.toegang import A
from leerpad.models import VersAfgerond, Voortgang
from leerpad.templatetags.opmaak import opmaak
from leerpad.tests.hulp import kort, maak_vers
from leerpad.views import woordstukken

pytestmark = pytest.mark.django_db


@pytest.mark.eis("FR-VRS-01")
def test_versscherm_toont_devanagari_transliteratie_en_vertaling(client_a, verzen):
    html = kort(client_a.get("/vers/D1/"))
    assert '<p class="verskaart__devanagari" lang="hi">जय हनुमान</p>' in html
    assert "jaya hanumāna" in html and "Vertaling van D1" in html
    assert "<h1>" in html and "Doha 1" in html


@pytest.mark.eis("FR-VRS-02", "FR-VRS-03")
def test_alle_lagen_openen_in_vrije_volgorde_en_gelezen_blijft_bewaard(client, student_a, verzen):
    inloggen(client, A)
    for soort in reversed(SOORTEN):
        antwoord = client.get(f"/vers/6/laag/{soort}/")
        assert antwoord.status_code == 200
        assert f"Tekst van {soort} bij 6." in kort(antwoord)
    gelezen = Voortgang.objects.filter(gebruiker=student_a, vers=verzen["6"])
    assert sorted(gelezen.values_list("soort", flat=True)) == sorted(SOORTEN)
    assert all(v.gelezen_op for v in gelezen)
    client.post("/uitloggen/")
    inloggen(client, A)
    html = kort(client.get("/vers/6/laag/klank/"))
    assert html.count("chip chip--gelezen") == 5 and html.count("chip chip--actief") == 1


@pytest.mark.eis("FR-VRS-03")
def test_zonder_laag_opent_de_eerste_die_nog_niet_gelezen_is(client_a, verzen):
    assert "Tekst van klank bij D1." in kort(client_a.get("/vers/D1/"))
    client_a.get("/vers/D1/laag/woord/")
    html = kort(client_a.get("/vers/D1/"))
    assert "Tekst van verhaal bij D1." in html  # klank en woord zijn gelezen


@pytest.mark.eis("FR-VRS-03")
def test_vers_afronden_blijft_na_uitloggen_en_kan_terug(client, student_a, verzen):
    inloggen(client, A)
    assert client.get("/vers/D1/afgerond/").status_code == 405
    antwoord = client.post("/vers/D1/afgerond/", {"laag": "stilte"})
    assert antwoord["Location"] == "/vers/D1/laag/stilte/"
    client.post("/uitloggen/")
    inloggen(client, A)
    assert VersAfgerond.objects.filter(gebruiker=student_a, vers=verzen["D1"]).exists()
    assert "Je hebt dit vers afgerond." in kort(client.get("/vers/D1/"))
    assert client.post("/vers/D1/afgerond/")["Location"] == "/vers/D1/"
    assert not VersAfgerond.objects.exists()


def test_afronden_vraagt_een_csrf_token(student_a, verzen):
    client = Client(enforce_csrf_checks=True)
    client.force_login(student_a)
    assert client.post("/vers/D1/afgerond/").status_code == 403
    assert not VersAfgerond.objects.exists()


@pytest.mark.eis("FR-VRS-04")
def test_woorden_uit_de_woordenlijst_zijn_aanklikbaar(client_a, db):
    maak_vers("2", 4, 1, "rāma dūta atulita bala dhāmā\naṃjani-putra pavanasuta nāmā")
    rama = Woord.objects.create(woord="Rāma dūta", betekenis="bode van *Rama*", verzen=["2"])
    zoon = Woord.objects.create(woord="Pavanasuta, Pavana-kumāra", betekenis="zoon", verzen=["2"])
    Woord.objects.create(woord="Kapīsa", betekenis="heer der apen", verzen=["1"])
    html = kort(client_a.get("/vers/2/laag/woord/"))
    assert f'<a href="#woord-{rama.pk}">rāma dūta</a>' in html
    assert f'<a href="#woord-{zoon.pk}">pavanasuta</a>' in html
    assert f'<div id="woord-{rama.pk}">' in html and "bode van <em>Rama</em>" in html
    assert "Kapīsa" not in html
    # In andere lagen staat de woordenlijst niet.
    assert "woord-" not in kort(client_a.get("/vers/2/laag/klank/"))


def test_woord_met_streepje_vindt_ook_de_vorm_zonder(db):
    vers = maak_vers("2", 4, 1, "jaya pavanakumāra")
    woord = Woord.objects.create(woord="Pavana-kumāra", betekenis="zoon", verzen=["2"])
    stukken, woorden = woordstukken(vers)
    assert stukken == [("jaya ", None), ("pavanakumāra", woord), ("", None)]
    assert woorden == [woord]


@pytest.mark.eis("FR-VRS-05", "FR-VRS-06")
def test_klank_en_stilte_tonen_hun_tekst_met_opmaak(client_a, verzen):
    Laag.objects.filter(vers__code="D1", soort="stilte").update(
        tekst="**Om mee te zitten:** wat ligt er op je spiegel?\n\n**Om te herhalen:** *nija manu*"
    )
    html = kort(client_a.get("/vers/D1/laag/stilte/"))
    assert "<p><strong>Om mee te zitten:</strong> wat ligt er op je spiegel?</p>" in html
    assert "<p><strong>Om te herhalen:</strong> <em>nija manu</em></p>" in html


def test_opmaak_escapet_eerst():
    tekst = "<script>x</script> *a* **b** ***c***\n\n- een\n- twee"
    assert opmaak(tekst) == (
        "<p>&lt;script&gt;x&lt;/script&gt; <em>a</em> <strong>b</strong> "
        "<strong><em>c</em></strong></p><ul><li>een</li><li>twee</li></ul>"
    )


@pytest.mark.eis("FR-VRS-07")
def test_vorig_en_volgend_vers_ook_bij_het_eerste_en_laatste(client_a, verzen):
    eerste = kort(client_a.get("/vers/D1/"))
    assert 'rel="prev"' not in eerste and 'href="/vers/D2/" rel="next"' in eerste
    assert 'class="kopbalk__terug" href="/pad/station/1/"' in eerste
    laatste = kort(client_a.get("/vers/SD/"))
    assert 'href="/vers/6/" rel="prev"' in laatste and 'rel="next"' not in laatste
    assert 'class="kopbalk__terug" href="/pad/station/6/"' in laatste


def test_htmx_verzoek_krijgt_alleen_het_laagvak(client_a, verzen):
    deel = client_a.get("/vers/D1/laag/verhaal/", headers={"HX-Request": "true"})
    html = kort(deel)
    assert html.lstrip().startswith('<div id="laagvak">') and "<html" not in html
    assert "Tekst van verhaal bij D1." in html
    assert "HX-Request" in deel["Vary"]
    heel = kort(client_a.get("/vers/D1/laag/verhaal/"))
    assert "<html" in heel and 'id="laagvak"' in heel
    assert 'hx-get="/vers/D1/laag/woord/"' in heel and 'href="/vers/D1/laag/woord/"' in heel
    terug = client_a.get(
        "/vers/D1/", headers={"HX-Request": "true", "HX-History-Restore-Request": "true"}
    )
    assert "<html" in kort(terug)


@pytest.mark.eis("FR-INH-02")
def test_wijziging_in_het_beheerscherm_is_meteen_zichtbaar(client_a, verzen):
    assert "Vertaling van D1" in kort(client_a.get("/vers/D1/"))
    Vers.objects.filter(code="D1").update(vertaling="Nieuwe vertaling van Loes")
    assert "Nieuwe vertaling van Loes" in kort(client_a.get("/vers/D1/"))


def test_versscherm_alleen_ingelogd(client, verzen):
    for adres in ("/vers/D1/", "/vers/D1/laag/klank/"):
        assert client.get(adres)["Location"].startswith("/inloggen/")
    assert client.post("/vers/D1/afgerond/")["Location"].startswith("/inloggen/")
    assert not VersAfgerond.objects.exists() and not Voortgang.objects.exists()


def test_onbekend_vers_of_laag_bestaat_niet(client_a, verzen):
    assert client_a.get("/vers/99/").status_code == 404
    assert client_a.get("/vers/D1/laag/onbekend/").status_code == 404


def test_voortgang_van_student_a_is_niet_zichtbaar_voor_b(client_a, client_b, verzen):
    for soort in SOORTEN:
        client_a.get(f"/vers/D1/laag/{soort}/")
    client_a.post("/vers/D1/afgerond/")
    html = kort(client_b.get("/vers/D1/laag/stilte/"))
    assert "chip--gelezen" not in html and "Je hebt dit vers afgerond." not in html
    assert 'tegel--verder" href="/vers/D1/"' in kort(client_b.get("/pad/"))


def test_voortgang_en_afgerond_als_tekst(student_a, verzen):
    gelezen = Voortgang.objects.create(gebruiker=student_a, vers=verzen["6"], soort="stilte")
    afgerond = VersAfgerond.objects.create(gebruiker=student_a, vers=verzen["SD"])
    assert (str(gelezen), str(afgerond)) == ("6 stilte", "SD")
