"""Reflecties schrijven, delen en beheren (FR-REF-01/02/03/05, FR-MAIL-03, SEC-TOE-02/03)."""

import pytest

from inhoud.models import Vers
from kern.tests.test_beheer import bevestig
from kern.tests.toegang import LERAAR
from leerpad.tests.hulp import kort, maak_vers
from meldingen.models import Uitgaand
from reflecties.models import Reflectie

pytestmark = pytest.mark.django_db
GEHEIM = "Vandaag voelde ik twijfel bij dit vers."


@pytest.fixture
def vers(db) -> Vers:
    return maak_vers("D1", 1, 1)


def schrijf(client, tekst: str = GEHEIM, code: str = "D1"):
    return client.post(f"/vers/{code}/reflectie/", {"tekst": tekst})


def mails(sjabloon: str = "reflectie_gedeeld"):
    return list(Uitgaand.objects.filter(sjabloon=sjabloon))


@pytest.mark.eis("FR-REF-01")
def test_reflectie_opslaan_en_terugzien_in_de_laag_stilte(client_a, student_a, vers):
    html = kort(client_a.get("/vers/D1/laag/stilte/"))
    assert 'action="/vers/D1/reflectie/"' in html and 'maxlength="5000"' in html
    assert "Je reflectie" not in kort(client_a.get("/vers/D1/laag/klank/"))
    antwoord = schrijf(client_a)
    assert antwoord["Location"] == "/vers/D1/laag/stilte/?opgeslagen#reflecties"
    schrijf(client_a, "Een tweede gedachte.")
    assert Reflectie.objects.filter(gebruiker=student_a, vers=vers).count() == 2
    html = kort(client_a.get(antwoord["Location"]))
    assert "Je reflectie is opgeslagen." in html
    assert GEHEIM in html and "Een tweede gedachte." in html


@pytest.mark.eis("FR-REF-01", "FR-REF-04")
def test_mijn_reflecties_nieuwste_eerst_met_vers_en_datum(client_a, vers):
    assert "Nog geen reflecties. Schrijf je eerste bij een vers." in kort(
        client_a.get("/reflecties/")
    )
    maak_vers("6", 8, 2)
    schrijf(client_a, "Eerst.")
    schrijf(client_a, "Daarna.", code="6")
    html = kort(client_a.get("/reflecties/"))
    assert html.index("Daarna.") < html.index("Eerst.")
    assert "Doha 1" in html and "Vers 6" in html and "<time datetime=" in html
    assert 'aria-current="page"' in html and "Privé" in html


@pytest.mark.eis("FR-REF-01")
def test_hooguit_5000_tekens_en_niet_leeg(client_a, vers):
    antwoord = schrijf(client_a, "x" * 5001)
    assert antwoord.status_code == 400
    assert "x" * 5001 in antwoord.content.decode()  # de tekst gaat niet verloren
    assert schrijf(client_a, "   ").status_code == 400
    assert not Reflectie.objects.exists()
    assert schrijf(client_a, "x" * 5000).status_code == 302
    assert client_a.get("/vers/D1/reflectie/").status_code == 405
    assert schrijf(client_a, code="99").status_code == 404


@pytest.mark.eis("FR-REF-02", "FR-REF-03", "FR-MAIL-03")
def test_standaard_prive_delen_aan_en_uit_en_maar_een_mail(client_a, student_a, leraar, vers):
    student_a.naam = "Arjuna"
    student_a.save()
    schrijf(client_a)
    reflectie = Reflectie.objects.get()
    assert not reflectie.gedeeld and reflectie.gedeeld_op is None
    assert client_a.get(f"/reflecties/{reflectie.pk}/delen/").status_code == 405

    assert client_a.post(f"/reflecties/{reflectie.pk}/delen/")["Location"] == "/reflecties/?gedeeld"
    reflectie.refresh_from_db()
    assert reflectie.gedeeld and reflectie.gedeeld_op
    [mail] = mails()
    assert mail.aan == LERAAR
    assert "Arjuna" in mail.tekst and "Arjuna" in mail.html
    link = f"/leraar/student/{student_a.kenmerk}/#reflecties"  # geen begeleider: de beheerder
    assert link in mail.tekst and link in mail.html
    assert GEHEIM not in mail.tekst + mail.html + mail.onderwerp
    assert "Gedeeld met je leraar" in kort(client_a.get("/reflecties/"))

    assert client_a.post(f"/reflecties/{reflectie.pk}/delen/")["Location"] == "/reflecties/?prive"
    reflectie.refresh_from_db()
    assert not reflectie.gedeeld
    client_a.post(f"/reflecties/{reflectie.pk}/delen/")
    reflectie.refresh_from_db()
    assert reflectie.gedeeld
    assert len(mails()) == 1  # alleen de eerste keer delen


@pytest.mark.eis("SEC-TOE-03", "FR-REF-02")
def test_leraar_ziet_een_niet_gedeelde_reflectie_nergens(
    client_a, client_leraar, student_a, vers, beheer_pad
):
    prive = Reflectie.objects.create(gebruiker=student_a, vers=vers, tekst=GEHEIM)
    gedeeld = Reflectie.objects.create(
        gebruiker=student_a, vers=vers, tekst="Dit mag Loes lezen.", gedeeld=True
    )
    bevestig(client_leraar, beheer_pad)
    lijst = f"{beheer_pad}reflecties/reflectie/"
    html = client_leraar.get(lijst).content.decode()
    assert "Dit mag Loes lezen." not in html  # de lijst toont geen tekst
    assert str(gedeeld.pk) in html and str(prive.pk) not in html
    assert (
        "Dit mag Loes lezen." in client_leraar.get(f"{lijst}{gedeeld.pk}/change/").content.decode()
    )
    for adres in (f"{prive.pk}/change/", f"{prive.pk}/history/", f"{prive.pk}/delete/"):
        assert client_leraar.get(f"{lijst}{adres}").status_code == 404, adres
    gezocht = client_leraar.get(lijst, {"q": "twijfel"}).content.decode()
    assert str(prive.pk) not in gezocht
    # Elke andere weg: de schermen van de student en het versscherm van de leraar zelf.
    for adres in ("wijzigen/", "verwijderen/"):
        assert client_leraar.get(f"/reflecties/{prive.pk}/{adres}").status_code == 404
    assert client_leraar.post(f"/reflecties/{prive.pk}/delen/").status_code == 404
    assert GEHEIM not in client_leraar.get("/reflecties/").content.decode()
    assert GEHEIM not in client_leraar.get("/vers/D1/laag/stilte/").content.decode()
    # Weer privé gezet: ook dan weg uit het beheerscherm.
    client_a.post(f"/reflecties/{gedeeld.pk}/delen/")
    assert client_leraar.get(f"{lijst}{gedeeld.pk}/change/").status_code == 404
    prive.refresh_from_db()
    assert not prive.gedeeld


@pytest.mark.eis("SEC-TOE-03")
def test_beheerscherm_kan_reflecties_niet_wijzigen_of_verwijderen(
    client_leraar, student_a, vers, beheer_pad
):
    gedeeld = Reflectie.objects.create(gebruiker=student_a, vers=vers, tekst="x", gedeeld=True)
    bevestig(client_leraar, beheer_pad)
    lijst = f"{beheer_pad}reflecties/reflectie/"
    assert client_leraar.get(f"{lijst}add/").status_code == 403
    assert client_leraar.get(f"{lijst}{gedeeld.pk}/delete/").status_code == 403
    client_leraar.post(f"{lijst}{gedeeld.pk}/change/", {"tekst": "anders"})
    gedeeld.refresh_from_db()
    assert gedeeld.tekst == "x"


@pytest.mark.eis("FR-REF-05")
def test_reflectie_wijzigen(client_a, vers):
    schrijf(client_a)
    reflectie = Reflectie.objects.get()
    adres = f"/reflecties/{reflectie.pk}/wijzigen/"
    assert GEHEIM in client_a.get(adres).content.decode()
    assert client_a.post(adres, {"tekst": "x" * 5001}).status_code == 200
    antwoord = client_a.post(adres, {"tekst": "Nu helderder."})
    assert antwoord["Location"] == "/reflecties/?gewijzigd"
    reflectie.refresh_from_db()
    assert reflectie.tekst == "Nu helderder."
    assert "Je reflectie is gewijzigd." in kort(client_a.get(antwoord["Location"]))


@pytest.mark.eis("FR-REF-05")
def test_verwijderen_na_bevestiging_is_weg_uit_de_database(client_a, vers):
    schrijf(client_a)
    reflectie = Reflectie.objects.get()
    adres = f"/reflecties/{reflectie.pk}/verwijderen/"
    assert "kan niet ongedaan worden" in kort(client_a.get(adres))
    assert Reflectie.objects.exists()  # bekijken verwijdert niets
    assert client_a.post(adres)["Location"] == "/reflecties/?verwijderd"
    assert not Reflectie.objects.filter(pk=reflectie.pk).exists()
    assert client_a.post(adres).status_code == 404


@pytest.mark.eis("SEC-TOE-02")
def test_student_b_kan_niets_met_een_reflectie_van_a(client_a, client_b, student_a, vers):
    schrijf(client_a)
    reflectie = Reflectie.objects.get()
    for adres in ("wijzigen/", "verwijderen/"):
        assert client_b.get(f"/reflecties/{reflectie.pk}/{adres}").status_code == 404
    assert client_b.post(f"/reflecties/{reflectie.pk}/wijzigen/", {"tekst": "B"}).status_code == 404
    assert client_b.post(f"/reflecties/{reflectie.pk}/delen/").status_code == 404
    assert client_b.post(f"/reflecties/{reflectie.pk}/verwijderen/").status_code == 404
    reflectie.refresh_from_db()
    assert reflectie.tekst == GEHEIM and not reflectie.gedeeld
    assert GEHEIM not in client_b.get("/reflecties/").content.decode()
    assert GEHEIM not in client_b.get("/vers/D1/laag/stilte/").content.decode()
    assert client_b.get("/reflecties/1/wijzigen/").status_code == 404  # geen oplopend nummer


@pytest.mark.eis("SEC-TOE-01")
def test_alleen_ingelogd(client, student_a, vers):
    reflectie = Reflectie.objects.create(gebruiker=student_a, vers=vers, tekst=GEHEIM)
    for adres in ("/reflecties/", f"/reflecties/{reflectie.pk}/wijzigen/"):
        assert client.get(adres)["Location"].startswith("/inloggen/?next="), adres
    assert client.post("/vers/D1/reflectie/", {"tekst": "x"})["Location"].startswith("/inloggen/")
    assert client.post(f"/reflecties/{reflectie.pk}/delen/")["Location"].startswith("/inloggen/")
    assert Reflectie.objects.count() == 1 and not Reflectie.objects.get().gedeeld
