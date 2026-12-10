"""Tien gebruiksscenario's van een leraar en de beheerder, van begin tot eind in Chromium (#164).

Rama begeleidt Sita, Lakshmana begeleidt Urmila; Loes is de beheerder. Leraren loggen in met
een code uit de app (tweestapsverificatie). Waar de student meedoet, heeft die een eigen browser.
"""

import os

import pytest
from django_otp.plugins.otp_totp.models import TOTPDevice

from accounts.models import Gebruiker
from accounts.tests.test_inloggen import maak
from begeleiding.models import Notitie, Reactie
from feedback.models import Feedback
from kern.tests.scenario import (
    browserfouten,
    link_uit_laatste_mail,
    log_in,
    log_in_met_code,
    schone_limieten,
)
from leerpad.models import VersAfgerond, Voortgang
from leerpad.tests.hulp import maak_vers
from meldingen.models import Uitgaand
from reflecties.models import Reflectie

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")  # Playwright heeft een eigen event-loop

pytestmark = [pytest.mark.browser, pytest.mark.django_db(transaction=True)]
__all__ = ["browserfouten", "schone_limieten"]  # fixtures uit scenario.py


def _leraar(email: str, naam: str, rol: str = "leraar", tweestap: bool = True) -> TOTPDevice:
    gebruiker = maak(email, rol=rol)
    Gebruiker.objects.filter(pk=gebruiker.pk).update(naam=naam)
    return TOTPDevice.objects.create(user=gebruiker, name="telefoon", confirmed=tweestap)


def _student(email: str, naam: str, begeleider: Gebruiker | None) -> Gebruiker:
    student = maak(email)
    Gebruiker.objects.filter(pk=student.pk).update(naam=naam, begeleider=begeleider)
    student.refresh_from_db()
    return student


@pytest.fixture
def klas(db):
    rama = _leraar("rama@voorbeeld.test", "Rama")
    lakshmana = _leraar("lakshmana@voorbeeld.test", "Lakshmana")
    return {
        "rama": rama,
        "sita": _student("sita@voorbeeld.test", "Sita", rama.user),
        "urmila": _student("urmila@voorbeeld.test", "Urmila", lakshmana.user),
    }


@pytest.fixture
def studentpagina(browser):
    """Een tweede browser met eigen cookies: de student naast de leraar."""
    context = browser.new_context()
    yield context.new_page()
    context.close()


def _inloggen_als_leraar(page, basis: str, apparaat: TOTPDevice) -> None:
    log_in_met_code(page, basis, apparaat)
    page.wait_for_url(lambda adres: "/inloggen/" not in adres)


def _detail(basis: str, student: Gebruiker) -> str:
    return f"{basis}/leraar/student/{student.kenmerk}/"


@pytest.mark.eis("FR-LER-01", "FR-LER-08", "SEC-TOE-02")
def test_l01_inloggen_met_code_en_alleen_eigen_studenten(page, live_server, klas, browserfouten):
    _inloggen_als_leraar(page, live_server.url, klas["rama"])
    page.goto(f"{live_server.url}/leraar/", wait_until="networkidle")
    assert "Jouw studenten" in page.inner_text(".kopbalk__ondertitel")
    tabel = page.inner_text("main")
    assert "Sita" in tabel and "Urmila" not in tabel
    page.click("main a:has-text('Sita')")
    page.wait_for_url(_detail(live_server.url, klas["sita"]))
    assert browserfouten == []


@pytest.mark.eis("FR-LER-02", "SEC-TOE-03")
def test_l02_pad_en_gedeelde_reflectie_wel_prive_niet(page, live_server, klas, browserfouten):
    sita = klas["sita"]
    d1 = maak_vers("D1", 1, 1)
    Voortgang.objects.create(gebruiker=sita, vers=d1, soort="klank")
    VersAfgerond.objects.create(gebruiker=sita, vers=d1)
    Reflectie.objects.create(gebruiker=sita, vers=d1, tekst="Dit mag Rama lezen.", gedeeld=True)
    Reflectie.objects.create(gebruiker=sita, vers=d1, tekst="Dit blijft van mij.")
    _inloggen_als_leraar(page, live_server.url, klas["rama"])
    page.goto(_detail(live_server.url, sita), wait_until="networkidle")
    scherm = page.inner_text("main")
    assert "1 van 1 verzen afgerond" in scherm
    assert "Dit mag Rama lezen." in scherm
    assert "Dit blijft van mij." not in page.content()
    assert browserfouten == []


@pytest.mark.eis("FR-LER-03")
def test_l03_notitie_opslaan_met_naam_van_de_schrijver(page, live_server, klas, browserfouten):
    _inloggen_als_leraar(page, live_server.url, klas["rama"])
    page.goto(_detail(live_server.url, klas["sita"]), wait_until="networkidle")
    page.fill("#id_tekst", "Oefent graag 's ochtends.")
    page.click("button:has-text('Notitie opslaan')")
    page.wait_for_url(_detail(live_server.url, klas["sita"]) + "#notities")
    notities = page.inner_text("main")
    assert "Oefent graag 's ochtends." in notities and "Rama" in notities
    assert Notitie.objects.get(student=klas["sita"]).schrijver == klas["rama"].user
    assert browserfouten == []


@pytest.mark.eis("FR-OPD-01", "FR-PAD-03", "FR-OPD-04", "FR-MAIL-03")
def test_l04_opdracht_geven_en_de_student_ziet_hem(
    page, studentpagina, live_server, klas, browserfouten
):
    d1 = maak_vers("D1", 1, 1)
    sita = klas["sita"]
    _inloggen_als_leraar(page, live_server.url, klas["rama"])
    page.goto(_detail(live_server.url, sita), wait_until="networkidle")
    page.select_option("#id_vers", value=str(d1.pk))
    page.fill("#id_toelichting", "Leer de eerste regel uit je hoofd.")
    page.fill("#id_streefdatum", "2030-01-15")
    page.click("button:has-text('Opdracht geven')")
    page.wait_for_url(_detail(live_server.url, sita) + "#opdrachten")
    assert "Nog niet gelezen" in page.inner_text("main")
    mail = Uitgaand.objects.get(sjabloon="nieuwe_opdracht")
    assert mail.aan == sita.email and "eerste regel" not in mail.tekst
    # De student ziet de opdracht bovenaan Mijn pad en als nieuw in Berichten (link uit de mail).
    log_in(studentpagina, live_server.url, sita.email)
    studentpagina.wait_for_url(f"{live_server.url}/pad/")
    kaart = studentpagina.inner_text(".opdracht")
    assert "Leer de eerste regel uit je hoofd." in kaart and "15 januari" in kaart
    studentpagina.goto(f"{live_server.url}{link_uit_laatste_mail('nieuwe_opdracht')}")
    assert "Nieuw" in studentpagina.inner_text("main")
    page.reload(wait_until="networkidle")
    assert "Gelezen, nog open" in page.inner_text("main")
    assert browserfouten == []


@pytest.mark.eis("FR-OPD-03", "FR-OPD-04", "FR-MAIL-03")
def test_l05_reageren_op_een_gedeelde_reflectie(
    page, studentpagina, live_server, klas, browserfouten
):
    sita = klas["sita"]
    reflectie = Reflectie.objects.create(
        gebruiker=sita, vers=maak_vers("D1", 1, 1), tekst="Ik voel me sterker.", gedeeld=True
    )
    _inloggen_als_leraar(page, live_server.url, klas["rama"])
    page.goto(_detail(live_server.url, sita), wait_until="networkidle")
    page.fill(f"#r{reflectie.pk}_tekst", "Mooi verwoord, ga zo door.")
    page.click(f"#reflectie-{reflectie.pk} button:has-text('Reageren')")
    page.wait_for_url(_detail(live_server.url, sita) + f"#reflectie-{reflectie.pk}")
    assert Reactie.objects.get(reflectie=reflectie).schrijver == klas["rama"].user
    assert "Mooi verwoord" not in Uitgaand.objects.get(sjabloon="reactie_leraar").tekst
    log_in(studentpagina, live_server.url, sita.email, naar="/berichten/")
    studentpagina.wait_for_url(f"{live_server.url}/berichten/")
    berichten = studentpagina.inner_text("main")
    assert "Mooi verwoord, ga zo door." in berichten and "Nieuw" in berichten
    assert browserfouten == []


@pytest.mark.eis("FR-LER-05", "FR-FBK-02")
def test_l06_feedback_van_eigen_studenten_verwerken(page, live_server, klas, browserfouten):
    d1 = maak_vers("D1", 1, 1)
    eigen = Feedback.objects.create(gebruiker=klas["sita"], vers=d1, tekst="Regel 2 klopt niet.")
    Feedback.objects.create(gebruiker=klas["urmila"], vers=d1, tekst="Van een andere klas.")
    _inloggen_als_leraar(page, live_server.url, klas["rama"])
    page.goto(f"{live_server.url}/leraar/feedback/", wait_until="networkidle")
    lijst = page.inner_text("main")
    assert "Regel 2 klopt niet." in lijst and "Van een andere klas." not in lijst
    page.select_option(f"#f{eigen.pk}_status", value="verwerkt")
    page.fill(f"#f{eigen.pk}_notitie_leraar", "Vertaling aangepast.")
    page.click(f"#feedback-{eigen.pk} button:has-text('Opslaan')")
    page.wait_for_url(f"{live_server.url}/leraar/feedback/#feedback-{eigen.pk}")
    eigen.refresh_from_db()
    assert (eigen.status, eigen.notitie_leraar) == ("verwerkt", "Vertaling aangepast.")
    assert browserfouten == []


@pytest.mark.eis("FR-LER-07")
def test_l07_beheerder_wijst_een_begeleider_toe(page, live_server, klas, browserfouten):
    loes = _leraar("loes@voorbeeld.test", "Loes", rol="beheerder")
    nieuw = _student("anjana@voorbeeld.test", "Anjana", None)
    _inloggen_als_leraar(page, live_server.url, loes)
    page.goto(f"{live_server.url}/leraar/", wait_until="networkidle")
    assert "Alle studenten" in page.inner_text(".kopbalk__ondertitel")
    tabel = page.inner_text("main")
    assert "Anjana" in tabel and "Urmila" in tabel
    page.goto(_detail(live_server.url, nieuw), wait_until="networkidle")
    page.select_option("#id_begeleider", value=str(klas["rama"].user.pk))
    page.click("button:has-text('Begeleider opslaan')")
    page.wait_for_url(_detail(live_server.url, nieuw))
    nieuw.refresh_from_db()
    assert nieuw.begeleider == klas["rama"].user
    assert browserfouten == []


@pytest.mark.eis("FR-LER-04")
def test_l08_blokkeren_en_weer_deblokkeren(page, studentpagina, live_server, klas):
    sita = klas["sita"]
    rij = f"#student-{sita.kenmerk}"
    log_in(studentpagina, live_server.url, sita.email)
    studentpagina.wait_for_url(f"{live_server.url}/pad/")
    _inloggen_als_leraar(page, live_server.url, klas["rama"])
    page.goto(f"{live_server.url}/leraar/aanmeldingen/", wait_until="networkidle")
    page.click(f"{rij} button:has-text('Blokkeren')")
    page.wait_for_selector(f"{rij} button:has-text('Deblokkeren')")
    # De lopende sessie van de student vervalt, en opnieuw inloggen lukt niet.
    studentpagina.goto(f"{live_server.url}/pad/", wait_until="networkidle")
    assert "/inloggen/" in studentpagina.url
    log_in(studentpagina, live_server.url, sita.email)
    studentpagina.wait_for_selector(".melding--fout")
    page.click(f"{rij} button:has-text('Deblokkeren')")
    page.wait_for_selector(f"{rij} button:text-is('Blokkeren')")
    # Na deblokkeren komt de oude sessie niet terug: de student logt opnieuw in.
    studentpagina.goto(f"{live_server.url}/pad/", wait_until="networkidle")
    assert "/inloggen/" in studentpagina.url
    log_in(studentpagina, live_server.url, sita.email)
    studentpagina.wait_for_url(f"{live_server.url}/pad/")


@pytest.mark.eis("SEC-SES-07")
def test_l09_beheerder_logt_een_student_overal_uit(
    page, studentpagina, live_server, klas, browserfouten
):
    sita = klas["sita"]
    loes = _leraar("loes@voorbeeld.test", "Loes", rol="beheerder")
    log_in(studentpagina, live_server.url, sita.email)
    studentpagina.wait_for_url(f"{live_server.url}/pad/")
    _inloggen_als_leraar(page, live_server.url, loes)
    page.goto(_detail(live_server.url, sita), wait_until="networkidle")
    page.click("button:has-text('Uitloggen op alle apparaten')")
    page.wait_for_selector("text=De student is op alle apparaten uitgelogd.")
    studentpagina.goto(f"{live_server.url}/pad/", wait_until="networkidle")
    assert "/inloggen/" in studentpagina.url
    # Uitloggen is geen blokkeren: opnieuw inloggen lukt meteen.
    log_in(studentpagina, live_server.url, sita.email)
    studentpagina.wait_for_url(f"{live_server.url}/pad/")
    assert browserfouten == []


@pytest.mark.eis("FR-LER-08", "SEC-TOE-02", "SEC-AUT-04")
def test_l10_zonder_tweestap_dicht_en_andermans_student_bestaat_niet(page, live_server, klas):
    # Bharata heeft tweestapsverificatie nog niet aan: geen studentgegevens.
    bharata = _leraar("bharata@voorbeeld.test", "Bharata", tweestap=False)
    _student("mandavi@voorbeeld.test", "Mandavi", bharata.user)
    log_in(page, live_server.url, bharata.user.email)
    page.wait_for_url(lambda adres: "/inloggen/" not in adres)
    antwoord = page.goto(f"{live_server.url}/leraar/")
    assert antwoord.status == 403
    assert "Eerst tweestapsverificatie" in page.inner_text("body")
    assert "Mandavi" not in page.content()
    # Rama ziet de student van Lakshmana niet: dat adres bestaat voor hem niet.
    page.context.clear_cookies()
    _inloggen_als_leraar(page, live_server.url, klas["rama"])
    assert page.goto(_detail(live_server.url, klas["urmila"])).status == 404
    assert "Urmila" not in page.content()
