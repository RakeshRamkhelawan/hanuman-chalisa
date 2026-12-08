"""Opdrachten, reacties en berichten (#49): FR-OPD-01 t/m 04, FR-MAIL-01/03, SEC-TOE-02.

Leraar Rama begeleidt Sita (student A), leraar Lakshmana begeleidt Urmila (student B).
"""

import pytest

from accounts.models import Gebruiker
from begeleiding.models import Opdracht, Reactie, ongelezen
from begeleiding.tests.test_begeleiding import klas  # noqa: F401  # fixture
from leerpad.tests.hulp import kort, maak_vers
from meldingen.models import Uitgaand
from reflecties.models import Reflectie

pytestmark = pytest.mark.django_db

OPDRACHT = "Zing dit vers elke ochtend drie keer"
REACTIE = "Mooi hoe je de ring beschrijft"


def _opdracht(klas, student="a", client="client_rama", **velden):  # noqa: F811
    gegevens = {"toelichting": OPDRACHT, "station": "2", "streefdatum": "2026-12-20", **velden}
    return klas[client].post(f"/leraar/student/{klas[student].kenmerk}/opdracht/", gegevens)


def _gedeeld(student, gedeeld=True):
    vers = maak_vers("V1", 1, 1)
    return Reflectie.objects.create(
        gebruiker=student, vers=vers, tekst="Over de ring", gedeeld=gedeeld
    )


@pytest.mark.eis("FR-OPD-01", "FR-OPD-04", "FR-MAIL-01", "FR-MAIL-03")
def test_opdracht_verschijnt_bij_de_student_met_mail(klas, client_a):  # noqa: F811
    antwoord = _opdracht(klas)
    assert antwoord["Location"] == f"/leraar/student/{klas['a'].kenmerk}/#opdrachten"
    opdracht = Opdracht.objects.get()
    assert (opdracht.station, opdracht.schrijver, opdracht.student) == (2, klas["rama"], klas["a"])
    mail = Uitgaand.objects.get(sjabloon="nieuwe_opdracht")
    assert mail.aan == klas["a"].email and "/berichten/" in mail.tekst
    assert OPDRACHT not in mail.tekst and OPDRACHT not in mail.html
    pad = kort(client_a.get("/pad/"))
    assert OPDRACHT in pad and "Station 2" in pad and "1 nieuw bericht" in pad
    berichten = kort(client_a.get("/berichten/"))
    assert OPDRACHT in berichten and "Nieuw" in berichten
    # Eenmaal gezien telt het niet meer als nieuw.
    assert "Nieuw" not in kort(client_a.get("/berichten/"))
    assert "nieuw bericht" not in kort(client_a.get("/pad/"))


@pytest.mark.eis("FR-OPD-02", "FR-LER-07", "SEC-TOE-02")
def test_student_rondt_af_en_de_leraar_ziet_het(klas, client_a, client_b):  # noqa: F811
    _opdracht(klas)
    opdracht = Opdracht.objects.get()
    adres = f"/berichten/{opdracht.pk}/afgerond/"
    assert client_b.post(adres).status_code == 404  # niet van Urmila
    assert client_a.post(adres)["Location"] == f"/berichten/#opdracht-{opdracht.pk}"
    opdracht.refresh_from_db()
    assert opdracht.afgerond_op is not None
    detail = f"/leraar/student/{klas['a'].kenmerk}/"
    assert "Afgerond op" in kort(klas["client_rama"].get(detail))
    assert OPDRACHT not in kort(client_a.get("/pad/"))  # afgerond: niet meer op Mijn pad
    # Verplaatst naar een andere leraar: de opdracht gaat mee.
    Gebruiker.objects.filter(pk=klas["a"].pk).update(begeleider=klas["lakshmana"])
    assert OPDRACHT in kort(klas["client_lakshmana"].get(detail))
    # En toch nog niet afgerond.
    client_a.post(adres)
    opdracht.refresh_from_db()
    assert opdracht.afgerond_op is None


@pytest.mark.eis("FR-OPD-03", "FR-MAIL-01", "FR-MAIL-03")
def test_reactie_op_een_gedeelde_reflectie(klas, client_a):  # noqa: F811
    reflectie = _gedeeld(klas["a"])
    antwoord = klas["client_rama"].post(
        f"/leraar/reflectie/{reflectie.pk}/reactie/", {"tekst": REACTIE}
    )
    assert antwoord["Location"] == f"/leraar/student/{klas['a'].kenmerk}/#reflectie-{reflectie.pk}"
    assert Reactie.objects.get().schrijver == klas["rama"]
    mail = Uitgaand.objects.get(sjabloon="reactie_leraar")
    assert mail.aan == klas["a"].email and REACTIE not in mail.tekst and REACTIE not in mail.html
    assert "Over de ring" not in mail.tekst
    assert REACTIE in kort(client_a.get("/reflecties/")) and "Rama" in kort(
        client_a.get("/reflecties/")
    )
    assert REACTIE in kort(client_a.get("/berichten/"))
    assert REACTIE in kort(klas["client_rama"].get(f"/leraar/student/{klas['a'].kenmerk}/"))


@pytest.mark.eis("SEC-TOE-02", "SEC-TOE-03")
def test_alleen_eigen_studenten_en_gedeelde_reflecties(klas, client_a):  # noqa: F811
    van_urmila = _gedeeld(klas["b"])
    prive = Reflectie.objects.create(gebruiker=klas["a"], vers=van_urmila.vers, tekst="Privé")
    for reflectie in (van_urmila, prive):
        adres = f"/leraar/reflectie/{reflectie.pk}/reactie/"
        assert klas["client_rama"].post(adres, {"tekst": REACTIE}).status_code == 404
    assert _opdracht(klas, client="client_lakshmana").status_code == 404
    assert client_a.post(f"/leraar/student/{klas['a'].kenmerk}/opdracht/").status_code == 404
    assert not Opdracht.objects.exists() and not Reactie.objects.exists()
    assert not Uitgaand.objects.filter(sjabloon__in=["nieuwe_opdracht", "reactie_leraar"]).exists()


@pytest.mark.eis("FR-OPD-04")
def test_ongelezen_teller_klopt(klas, client_a):  # noqa: F811
    _opdracht(klas)
    _opdracht(klas, toelichting="Lees de laag Verhaal", station="", streefdatum="")
    reflectie = _gedeeld(klas["a"])
    klas["client_rama"].post(f"/leraar/reflectie/{reflectie.pk}/reactie/", {"tekst": REACTIE})
    assert ongelezen(klas["a"]) == 3 and ongelezen(klas["b"]) == 0
    assert "3 nieuwe berichten" in kort(client_a.get("/pad/"))
    client_a.get("/berichten/")
    assert ongelezen(klas["a"]) == 0


def test_opdracht_zonder_toelichting_geeft_een_melding(klas):  # noqa: F811
    antwoord = _opdracht(klas, toelichting="")
    assert antwoord.status_code == 400 and "Dit veld is verplicht." in kort(antwoord)
    assert not Opdracht.objects.exists()
