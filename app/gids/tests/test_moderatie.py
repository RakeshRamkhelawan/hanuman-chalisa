"""Moderatie, schorsing en signalering van de gids (#46): FR-GDS-12/14, SEC-GDS-01/02/04/05,
FR-OPN-05. Alle aanroepen naar Mistral gaan naar de nep-Mistral uit hulp.py."""

# pylint: disable=too-many-arguments,too-many-positional-arguments

from datetime import timedelta

import pytest
from django.utils import timezone

from accounts.models import Gebruiker
from gids.models import Bericht
from gids.tests.hulp import geef_toestemming
from kern.models import Beveiligingslog
from leerpad.tests.hulp import kort
from meldingen.models import Uitgaand

pytestmark = pytest.mark.django_db
ADRES = "/vers/D1/gids/"
WEIGERING = "Op deze vraag ga ik niet in."


def klaar(gebruiker: Gebruiker) -> None:
    """Toestemming en een account van langer dan 3 dagen geleden."""
    geef_toestemming(gebruiker)
    Gebruiker.objects.filter(pk=gebruiker.pk).update(aangemaakt=timezone.now() - timedelta(days=10))


def vraag(client, tekst: str = "Wat betekent Hanuman?"):
    return client.post(ADRES, {"vraag": tekst})


def eerder(uren: float) -> None:
    """Alle berichten tot nu toe zoveel uur ouder maken."""
    for bericht in Bericht.objects.all():
        Bericht.objects.filter(pk=bericht.pk).update(
            aangemaakt=bericht.aangemaakt - timedelta(hours=uren)
        )


@pytest.mark.eis("FR-GDS-12", "SEC-GDS-01", "SEC-GDS-05")
def test_afgekeurde_vraag_geen_aanroep_hoofdmodel_en_prive_bewaard(
    client_a, student_a, vers, nep_mistral, settings
):
    klaar(student_a)
    nep_mistral.afgekeurd_vraag = {"hate_and_discrimination"}
    antwoord = vraag(client_a, "Een kwetsende vraag.")
    assert antwoord.status_code == 302
    assert nep_mistral.chat == []  # geen hoofdmodel
    assert [v["url"].rsplit("/", 1)[-1] for v in nep_mistral.verzoeken] == ["moderations"]
    moderatie = nep_mistral.moderaties[0]["json"]
    assert moderatie == {
        "model": settings.MODERATIE_MODEL,
        "input": [{"role": "user", "content": "Een kwetsende vraag."}],
    }
    student, gids = Bericht.objects.order_by("pk")
    assert (student.rol, student.tekst, student.geweigerd) == (
        "student",
        "Een kwetsende vraag.",
        "hate_and_discrimination",
    )
    assert gids.geweigerd == "hate_and_discrimination" and gids.tekst.startswith(WEIGERING)
    html = kort(client_a.get(ADRES))
    assert WEIGERING in html and "Bronnen:" not in html


@pytest.mark.eis("FR-GDS-12")
def test_afgekeurd_antwoord_wordt_niet_getoond_of_bewaard(client_a, student_a, vers, nep_mistral):
    klaar(student_a)
    nep_mistral.antwoord = "Een schadelijk antwoord."
    nep_mistral.afgekeurd_antwoord = {"dangerous"}
    vraag(client_a)
    assert len(nep_mistral.chat) == 1
    invoer = nep_mistral.moderaties[-1]["json"]["input"]
    assert invoer == [
        {"role": "user", "content": "Wat betekent Hanuman?"},
        {"role": "assistant", "content": "Een schadelijk antwoord."},
    ]
    assert not Bericht.objects.filter(tekst__contains="schadelijk").exists()
    html = kort(client_a.get(ADRES))
    assert "Een schadelijk antwoord." not in html and WEIGERING in html


@pytest.mark.eis("SEC-GDS-02", "FR-GDS-09")
def test_moderatie_onbereikbaar_geen_hoofdmodel_en_niets_bewaard(
    client_a, student_a, vers, nep_mistral
):
    klaar(student_a)
    nep_mistral.status = 500
    antwoord = vraag(client_a)
    assert antwoord.status_code == 503
    assert "De gids is nu niet beschikbaar." in kort(antwoord)
    assert nep_mistral.chat == [] and len(nep_mistral.moderaties) == 1
    assert not Bericht.objects.exists()


@pytest.mark.eis("FR-GDS-12")
def test_hulpvragen_gaan_wel_naar_de_gids(client_a, student_a, vers, nep_mistral):
    """Gezondheid en zelfbeschadiging weigert de app niet: de gids verwijst dan naar hulp."""
    klaar(student_a)
    nep_mistral.afgekeurd_vraag = {"health", "selfharm", "pii"}
    vraag(client_a, "Ik voel me heel somber, helpt de Chalisa?")
    assert len(nep_mistral.chat) == 1
    assert not Bericht.objects.exclude(geweigerd="").exists()


@pytest.mark.eis("FR-GDS-14", "SEC-GDS-04", "FR-MAIL-03", "SEC-LOG-01")
def test_drie_weigeringen_in_24_uur_schorsen_en_melden_zonder_tekst(
    client_a, student_a, leraar, vers, nep_mistral
):
    klaar(student_a)
    nep_mistral.afgekeurd_vraag = {"sexual"}
    for i in range(2):
        vraag(client_a, f"Geheime vraag {i}.")
    assert not Uitgaand.objects.exists()
    nep_mistral.afgekeurd_vraag = {"violence_and_threats"}
    vraag(client_a, "Geheime vraag 2.")
    mail = Uitgaand.objects.get()
    assert mail.aan == leraar.email and mail.sjabloon == "gids_signalering"
    for tekst in (mail.tekst, mail.html):
        assert student_a.naam in tekst and "3" in tekst
        assert "geweld of bedreiging, seksueel" in tekst
        assert "Geheime vraag" not in tekst
    assert Beveiligingslog.objects.filter(
        gebeurtenis=Beveiligingslog.Soort.GIDS_GESCHORST, gebruiker_id=student_a.pk
    ).exists()
    # Geschorst: geen aanroep meer, een nette melding, en geen tweede mail.
    nep_mistral.verzoeken.clear()
    nep_mistral.afgekeurd_vraag = set()
    antwoord = vraag(client_a, "Wat betekent Hanuman?")
    assert antwoord.status_code == 400
    assert "is daarom even uit voor jouw account" in kort(antwoord)
    assert nep_mistral.verzoeken == [] and Uitgaand.objects.count() == 1
    # Na 24 uur werkt de gids weer.
    eerder(24.5)
    assert vraag(client_a, "Wat betekent Hanuman?").status_code == 302
    assert len(nep_mistral.chat) == 1


@pytest.mark.eis("FR-GDS-14")
def test_weigeringen_verspreid_over_meer_dan_24_uur_schorsen_niet(
    client_a, student_a, leraar, vers, nep_mistral
):
    klaar(student_a)
    nep_mistral.afgekeurd_vraag = {"criminal"}
    vraag(client_a, "Eerste.")
    eerder(25)
    vraag(client_a, "Tweede.")
    vraag(client_a, "Derde.")
    assert not Uitgaand.objects.exists()
    nep_mistral.afgekeurd_vraag = set()
    assert vraag(client_a).status_code == 302


@pytest.mark.eis("SEC-GDS-05")
def test_geweigerde_vraag_gaat_niet_mee_naar_het_hoofdmodel(client_a, student_a, vers, nep_mistral):
    klaar(student_a)
    nep_mistral.afgekeurd_vraag = {"hate_and_discrimination"}
    vraag(client_a, "Een kwetsende vraag.")
    nep_mistral.afgekeurd_vraag = set()
    vraag(client_a, "Wat betekent Hanuman?")
    berichten = str(nep_mistral.chat[-1]["json"]["messages"])
    assert "Een kwetsende vraag." not in berichten and WEIGERING not in berichten


@pytest.mark.eis("FR-OPN-05")
def test_gebruiksregels_in_de_voorwaarden_en_gelinkt_vanuit_de_gids(
    client, client_a, student_a, vers
):
    html = kort(client.get("/voorwaarden/"))
    assert 'id="gids"' in html and "Regels voor de gids" in html
    assert "drie keer binnen 24 uur" in html and "nooit wat je vroeg" in html
    klaar(student_a)
    assert 'href="/voorwaarden/#gids"' in kort(client_a.get(ADRES))
