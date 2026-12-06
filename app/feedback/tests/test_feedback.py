"""Feedbackknop en -formulier (FR-FBK-01, FR-MAIL-03)."""

import pytest

from feedback.models import Feedback
from feedback.views import PER_DAG
from kern.tests.test_beheer import bevestig
from kern.tests.toegang import LERAAR
from leerpad.tests.hulp import kort, maak_vers
from meldingen.models import Uitgaand

pytestmark = pytest.mark.django_db
TEKST = "De uitspraak bij de klank klinkt anders dan ik dacht."


def mails():
    return list(Uitgaand.objects.filter(sjabloon="nieuwe_feedback"))


@pytest.mark.eis("FR-FBK-01")
def test_knop_geef_feedback_bij_elk_vers_en_op_mijn_pad(client_a):
    maak_vers("D1", 1, 1)
    assert 'href="/feedback/?vers=D1"' in kort(client_a.get("/vers/D1/"))
    assert 'href="/feedback/"' in kort(client_a.get("/pad/"))
    html = kort(client_a.get("/feedback/?vers=D1"))
    assert "Over Doha 1" in html and 'name="vers" value="D1"' in html
    assert 'maxlength="2000"' in html


@pytest.mark.eis("FR-FBK-01", "FR-MAIL-03")
def test_feedback_bij_een_vers_opgeslagen_en_gemeld_zonder_tekst(
    client_a, client_leraar, student_a, beheer_pad
):
    vers = maak_vers("D1", 1, 1)
    student_a.naam = "Arjuna"
    student_a.save()
    antwoord = client_a.post("/feedback/", {"tekst": TEKST, "vers": "D1"})
    assert antwoord["Location"] == "/feedback/?verstuurd=&vers=D1"
    feedback = Feedback.objects.get()
    assert (feedback.gebruiker, feedback.vers, feedback.tekst) == (student_a, vers, TEKST)
    assert feedback.status == Feedback.Status.NIEUW
    [mail] = mails()
    assert mail.aan == LERAAR and "Arjuna" in mail.tekst
    link = f"{beheer_pad}feedback/feedback/{feedback.pk}/change/"
    assert link in mail.tekst and link in mail.html
    assert TEKST not in mail.tekst + mail.html + mail.onderwerp
    assert "Je feedback is verstuurd" in kort(client_a.get(antwoord["Location"]))
    # De leraar leest hem in het beheerscherm, maar wijzigt er (nog) niets.
    bevestig(client_leraar, beheer_pad)
    assert TEKST in client_leraar.get(link).content.decode()
    assert client_leraar.get(f"{beheer_pad}feedback/feedback/add/").status_code == 403


@pytest.mark.eis("FR-FBK-01")
def test_algemene_feedback_en_hooguit_2000_tekens(client_a):
    assert client_a.post("/feedback/", {"tekst": "x" * 2001}).status_code == 200
    assert not Feedback.objects.exists()
    assert client_a.post("/feedback/", {"tekst": "x" * 2000})["Location"] == "/feedback/?verstuurd="
    assert Feedback.objects.get().vers is None


@pytest.mark.eis("FR-FBK-01")
def test_grens_per_dag(client_a, leraar):
    for _ in range(PER_DAG):
        assert client_a.post("/feedback/", {"tekst": TEKST}).status_code == 302
    antwoord = client_a.post("/feedback/", {"tekst": TEKST})
    assert antwoord.status_code == 429
    assert "al veel feedback" in kort(antwoord)
    assert Feedback.objects.count() == len(mails()) == PER_DAG


@pytest.mark.eis("SEC-TOE-01")
def test_alleen_ingelogd(client):
    assert client.get("/feedback/")["Location"].startswith("/inloggen/?next=")
    assert client.post("/feedback/", {"tekst": TEKST})["Location"].startswith("/inloggen/")
    assert not Feedback.objects.exists()
