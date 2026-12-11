"""Leraarsoverzicht en studentdetail (#48): FR-LER-01/02/03/07/08, SEC-TOE-02/03, ADR 0035.

Twee leraren, elk met een eigen student, en de beheerder (Loes, fixture `leraar`) die alles ziet.
"""

from datetime import timedelta

import pytest
from django.test import Client
from django.utils import timezone
from django_otp.plugins.otp_totp.models import TOTPDevice

from accounts.models import Gebruiker
from accounts.tests.test_inloggen import inloggen, maak
from begeleiding.models import Notitie
from feedback.models import Feedback
from gids.models import Bericht, Gesprek
from gids.vraag import _signaleer
from kern.models import Beveiligingslog
from leerpad.models import VersAfgerond, Voortgang
from leerpad.tests.hulp import kort, maak_vers
from meldingen.models import Uitgaand
from reflecties.models import Reflectie

GEHEIM = "Dit blijft van mij alleen"
GEDEELD = "Dit mag mijn leraar lezen"
GESPREK = "Mijn vraag aan de gids over thuis"


def _leraar(email: str, naam: str, tweestap: bool = True) -> tuple[Gebruiker, Client]:
    gebruiker = maak(email, rol="leraar")
    Gebruiker.objects.filter(pk=gebruiker.pk).update(naam=naam)
    client = Client()
    assert inloggen(client, email).status_code == 302
    if tweestap:  # na het inloggen, anders vraagt het inloggen om een code
        TOTPDevice.objects.create(user=gebruiker, name="telefoon", confirmed=True)
    return gebruiker, client


@pytest.fixture
def klas(db, student_a, student_b):
    """Leraar Rama met student A (Sita), leraar Lakshmana met student B (Urmila)."""
    rama, client_rama = _leraar("rama@voorbeeld.test", "Rama")
    lakshmana, client_lakshmana = _leraar("lakshmana@voorbeeld.test", "Lakshmana")
    Gebruiker.objects.filter(pk=student_a.pk).update(begeleider=rama, naam="Sita")
    Gebruiker.objects.filter(pk=student_b.pk).update(begeleider=lakshmana, naam="Urmila")
    student_a.refresh_from_db()
    student_b.refresh_from_db()
    return {
        "rama": rama,
        "client_rama": client_rama,
        "lakshmana": lakshmana,
        "client_lakshmana": client_lakshmana,
        "a": student_a,
        "b": student_b,
    }


def _detail(student: Gebruiker) -> str:
    return f"/leraar/student/{student.kenmerk}/"


@pytest.mark.eis("FR-LER-08", "SEC-TOE-02")
def test_een_leraar_ziet_alleen_de_eigen_studenten(klas):
    overzicht = kort(klas["client_rama"].get("/leraar/"))
    assert "Sita" in overzicht and "Urmila" not in overzicht
    assert klas["client_rama"].get(_detail(klas["a"])).status_code == 200
    assert klas["client_rama"].get(_detail(klas["b"])).status_code == 404
    weigering = Beveiligingslog.objects.filter(gebeurtenis=Beveiligingslog.Soort.TOEGANG_GEWEIGERD)
    assert weigering.filter(gebruiker_id=klas["rama"].pk).exists()
    # Ook schrijven bij een student van een ander bestaat niet.
    antwoord = klas["client_rama"].post(_detail(klas["b"]) + "notitie/", {"tekst": "Hallo"})
    assert antwoord.status_code == 404
    assert not Notitie.objects.exists()


@pytest.mark.eis("FR-LER-01", "FR-LER-08")
def test_de_beheerder_ziet_iedereen(klas, client_leraar):
    overzicht = kort(client_leraar.get("/leraar/"))
    assert "Sita" in overzicht and "Urmila" in overzicht
    assert "Alle studenten" in overzicht and "Rama" in overzicht  # kolom begeleider
    assert client_leraar.get(_detail(klas["b"])).status_code == 200


def test_student_en_anoniem_komen_er_niet_in(client, client_a, klas):
    assert client.get("/leraar/").status_code == 404
    assert client_a.get("/leraar/").status_code == 404
    assert client_a.get(_detail(klas["a"])).status_code == 404


@pytest.mark.eis("FR-LER-01")
def test_overzicht_met_station_laatste_activiteit_en_staat_stil(klas):
    vers = maak_vers("V1", 1, 3)
    Voortgang.objects.create(gebruiker=klas["a"], vers=vers, soort="klank")
    stil = maak("stil@voorbeeld.test")
    Gebruiker.objects.filter(pk=stil.pk).update(
        naam="Kaikeyi",
        begeleider=klas["rama"],
        laatst_actief=timezone.now() - timedelta(days=15),
        aangemaakt=timezone.now() - timedelta(days=40),
    )
    html = kort(klas["client_rama"].get("/leraar/"))
    sita = html.split("Sita")[1].split("</tr>")[0]
    kaikeyi = html.split("Kaikeyi")[1].split("</tr>")[0]
    assert '<td data-label="Station"> 3 </td>' in sita and "Nieuw" in sita
    assert "Nog niet begonnen" in kaikeyi and "Staat stil" in kaikeyi
    assert '<span class="kerncijfer__getal">2</span>' in html  # studenten
    assert '<span class="kerncijfer__getal">1</span>' in html  # actief en staat stil


@pytest.mark.eis("FR-LER-02", "SEC-TOE-03")
def test_detail_toont_pad_en_gedeelde_reflecties_maar_niets_privés(klas):
    vers = maak_vers("V1", 1, 1)
    Voortgang.objects.create(gebruiker=klas["a"], vers=vers, soort="klank")
    Voortgang.objects.create(gebruiker=klas["a"], vers=vers, soort="verhaal")
    VersAfgerond.objects.create(gebruiker=klas["a"], vers=vers)
    Reflectie.objects.create(gebruiker=klas["a"], vers=vers, tekst=GEHEIM)
    Reflectie.objects.create(gebruiker=klas["a"], vers=vers, tekst=GEDEELD, gedeeld=True)
    gesprek = Gesprek.objects.create(gebruiker=klas["a"], vers=vers)
    Bericht.objects.create(gesprek=gesprek, rol=Bericht.Rol.STUDENT, tekst=GESPREK)
    html = kort(klas["client_rama"].get(_detail(klas["a"])))
    assert "1 van 1 verzen afgerond" in html
    assert "Klank, Verhaal" in html and "Afgerond" in html
    assert GEDEELD in html
    assert GEHEIM not in html and GESPREK not in html


@pytest.mark.eis("FR-LER-03", "FR-LER-07")
def test_notities_gaan_mee_naar_de_volgende_leraar(klas, client_leraar, client_a):
    klas["client_rama"].post(_detail(klas["a"]) + "notitie/", {"tekst": "Oefent graag hardop"})
    notitie = Notitie.objects.get()
    assert notitie.schrijver == klas["rama"] and notitie.student == klas["a"]
    # De beheerder verplaatst Sita naar Lakshmana; dat komt in het log.
    antwoord = client_leraar.post(
        _detail(klas["a"]) + "begeleider/", {"begeleider": klas["lakshmana"].pk}
    )
    assert antwoord.status_code == 302
    klas["a"].refresh_from_db()
    assert klas["a"].begeleider == klas["lakshmana"]
    regel = Beveiligingslog.objects.get(gebeurtenis=Beveiligingslog.Soort.BEGELEIDER_GEWIJZIGD)
    assert regel.extra["van"] == klas["rama"].pk and regel.extra["naar"] == klas["lakshmana"].pk
    # De nieuwe leraar ziet de notitie met de naam van wie hem schreef; de vorige niets meer.
    html = kort(klas["client_lakshmana"].get(_detail(klas["a"])))
    assert "Oefent graag hardop" in html and "Rama" in html
    assert "kan ze wel inzien via Mijn gegevens" in html  # #148
    assert klas["client_rama"].get(_detail(klas["a"])).status_code == 404
    assert "Sita" not in kort(klas["client_rama"].get("/leraar/"))
    # De student ziet de notitie nergens; wel wie haar begeleidt.
    account = kort(client_a.get("/account/"))
    assert "Oefent graag hardop" not in account and "Lakshmana begeleidt je." in account
    # Wel in Mijn gegevens: het inzagerecht (AVG art. 15, #148).
    assert "Oefent graag hardop" in kort(client_a.get("/account/gegevens/"))


@pytest.mark.eis("FR-LER-07")
def test_alleen_de_beheerder_koppelt(klas):
    antwoord = klas["client_rama"].post(
        _detail(klas["a"]) + "begeleider/", {"begeleider": klas["rama"].pk}
    )
    assert antwoord.status_code == 404
    assert "Begeleider opslaan" not in kort(klas["client_rama"].get(_detail(klas["a"])))
    assert not Beveiligingslog.objects.filter(
        gebeurtenis=Beveiligingslog.Soort.BEGELEIDER_GEWIJZIGD
    ).exists()


@pytest.mark.eis("FR-LER-07")
def test_terug_naar_de_beheerder(klas, client_leraar):
    client_leraar.post(_detail(klas["a"]) + "begeleider/", {"begeleider": ""})
    klas["a"].refresh_from_db()
    assert klas["a"].begeleider is None
    assert klas["client_rama"].get(_detail(klas["a"])).status_code == 404


def test_een_leraar_zonder_tweestap_ziet_geen_studentgegevens(klas):
    bharata, client = _leraar("bharata@voorbeeld.test", "Bharata", tweestap=False)
    Gebruiker.objects.filter(pk=klas["b"].pk).update(begeleider=bharata)
    antwoord = client.get("/leraar/")
    assert antwoord.status_code == 403
    html = kort(antwoord)
    assert "Tweestapsverificatie aanzetten" in html and "Urmila" not in html
    assert client.get(_detail(klas["b"])).status_code == 403


def test_alleen_de_beheerder_komt_in_het_beheerscherm(klas, leraar):
    leraar.refresh_from_db()
    assert leraar.is_staff and not klas["rama"].is_staff


@pytest.mark.eis("FR-LER-07")
def test_een_gedeelde_reflectie_gaat_naar_de_eigen_leraar(klas, client_a, client_b, leraar):
    vers = maak_vers("V1", 1, 1)
    reflectie = Reflectie.objects.create(gebruiker=klas["a"], vers=vers, tekst=GEDEELD)
    client_a.post(f"/reflecties/{reflectie.pk}/delen/")
    gedeeld = Uitgaand.objects.filter(sjabloon="reflectie_gedeeld")
    mail = gedeeld.get()
    assert mail.aan == klas["rama"].email and _detail(klas["a"]) in mail.tekst
    assert GEDEELD not in mail.tekst
    # Zonder eigen leraar gaat de mail naar de beheerder.
    Gebruiker.objects.filter(pk=klas["b"].pk).update(begeleider=None)
    reflectie = Reflectie.objects.create(gebruiker=klas["b"], vers=vers, tekst=GEDEELD)
    client_b.post(f"/reflecties/{reflectie.pk}/delen/")
    assert gedeeld.latest("aangemaakt").aan == leraar.email


# --- #50: feedback, aanmeldingen, blokkeren en signaleringen ---------------------------------


@pytest.mark.eis("FR-LER-05", "FR-FBK-02")
def test_feedback_eigen_studenten_en_status_bewaard(klas, client_leraar):
    van_a = Feedback.objects.create(gebruiker=klas["a"], tekst="Feedback van Sita")
    van_b = Feedback.objects.create(gebruiker=klas["b"], tekst="Feedback van Urmila")
    html = kort(klas["client_rama"].get("/leraar/feedback/"))
    assert "Feedback van Sita" in html and "Feedback van Urmila" not in html
    beheer = kort(client_leraar.get("/leraar/feedback/"))
    assert "Feedback van Sita" in beheer and "Feedback van Urmila" in beheer
    gegevens = {"status": "verwerkt", "notitie_leraar": "Aangepast in de les"}
    antwoord = klas["client_rama"].post(f"/leraar/feedback/{van_a.pk}/", gegevens)
    assert antwoord["Location"] == f"/leraar/feedback/#feedback-{van_a.pk}"
    van_a.refresh_from_db()
    assert (van_a.status, van_a.notitie_leraar) == ("verwerkt", "Aangepast in de les")
    # Feedback van een andere student bestaat voor deze leraar niet.
    assert klas["client_rama"].post(f"/leraar/feedback/{van_b.pk}/", gegevens).status_code == 404
    van_b.refresh_from_db()
    assert van_b.status == Feedback.Status.NIEUW


@pytest.mark.eis("FR-MAIL-03")
def test_nieuwe_feedback_naar_de_eigen_leraar_en_de_beheerder(klas, client_a, client_b, leraar):
    feedback = Uitgaand.objects.filter(sjabloon="nieuwe_feedback")
    client_a.post("/feedback/", {"tekst": "Graag langzamer"})
    ontvangers = set(feedback.values_list("aan", flat=True))
    assert ontvangers == {klas["rama"].email, leraar.email}
    feedback.delete()
    Gebruiker.objects.filter(pk=klas["b"].pk).update(begeleider=None)
    client_b.post("/feedback/", {"tekst": "Graag langzamer"})
    assert list(feedback.values_list("aan", flat=True)) == [leraar.email]


@pytest.mark.eis("FR-LER-04", "SEC-LOG-01")
def test_blokkeren_eigen_student_kan_niet_meer_inloggen(klas, client_a):
    rama = klas["client_rama"]
    html = kort(rama.get("/leraar/aanmeldingen/"))
    assert "Sita" in html and "Urmila" not in html and "Anders" in html
    adres = f"/leraar/student/{klas['a'].kenmerk}/blokkeren/"
    assert rama.post(adres)["Location"] == f"/leraar/aanmeldingen/#student-{klas['a'].kenmerk}"
    klas["a"].refresh_from_db()
    assert klas["a"].geblokkeerd
    assert Beveiligingslog.objects.filter(
        gebeurtenis=Beveiligingslog.Soort.STUDENT_GEBLOKKEERD,
        gebruiker_id=klas["a"].pk,
        extra__door=klas["rama"].pk,
    ).exists()
    # Een lopende sessie is weg, en opnieuw inloggen lukt niet.
    assert client_a.get("/pad/").status_code == 302
    assert inloggen(Client(), klas["a"].email).status_code != 302
    # Deblokkeren, vanaf het studentdetail.
    assert rama.post(adres, {"terug": "student"})["Location"] == _detail(klas["a"])
    klas["a"].refresh_from_db()
    assert not klas["a"].geblokkeerd
    assert client_a.get("/pad/").status_code == 302  # de oude sessie komt niet terug (#164)
    assert inloggen(Client(), klas["a"].email).status_code == 302
    # Een student van een andere leraar blokkeren kan niet.
    andere = f"/leraar/student/{klas['b'].kenmerk}/blokkeren/"
    assert rama.post(andere).status_code == 404
    klas["b"].refresh_from_db()
    assert not klas["b"].geblokkeerd


@pytest.mark.eis("FR-LER-04")
def test_de_beheerder_blokkeert_iedereen(klas, client_leraar):
    assert kort(client_leraar.get("/leraar/aanmeldingen/")).count("Blokkeren") >= 2
    client_leraar.post(f"/leraar/student/{klas['b'].kenmerk}/blokkeren/")
    klas["b"].refresh_from_db()
    assert klas["b"].geblokkeerd


def test_feedback_en_aanmeldingen_niet_voor_studenten(client_a, klas):
    for adres in ("/leraar/feedback/", "/leraar/aanmeldingen/"):
        assert client_a.get(adres).status_code == 404
    assert client_a.post(f"/leraar/student/{klas['a'].kenmerk}/blokkeren/").status_code == 404


@pytest.mark.eis("FR-GDS-14")
def test_signalering_naar_de_eigen_leraar_en_zichtbaar_zonder_vraag(klas, leraar):
    vers = maak_vers("V1", 1, 1)
    gesprek = Gesprek.objects.create(gebruiker=klas["a"], vers=vers)
    for soort in ("sexual", "sexual", "violence_and_threats"):
        Bericht.objects.create(
            gesprek=gesprek, rol=Bericht.Rol.STUDENT, tekst=GESPREK, geweigerd=soort
        )
    _signaleer(klas["a"])
    signaleringen = Uitgaand.objects.filter(sjabloon="gids_signalering")
    ontvangers = set(signaleringen.values_list("aan", flat=True))
    assert ontvangers == {klas["rama"].email, leraar.email}
    html = kort(klas["client_rama"].get(_detail(klas["a"])))
    assert "Signaleringen van de gids" in html and "3 geweigerde vragen" in html
    assert "geweld of bedreiging, seksueel" in html and GESPREK not in html
