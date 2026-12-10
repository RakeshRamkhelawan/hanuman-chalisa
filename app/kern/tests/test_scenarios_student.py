"""Vijftien gebruiksscenario's van een student, van begin tot eind in Chromium (#164).

Elk scenario doet wat een student doet (klikken, typen), controleert wat er op het scherm staat
en in de database, en eindigt zonder foutmeldingen in de browser (CSP, JavaScript).
"""

import json
import os
import secrets
from pathlib import Path

import httpx
import pytest

from accounts.models import Gebruiker
from accounts.tests.test_inloggen import WACHTWOORD, maak
from begeleiding.models import Opdracht
from feedback.models import Feedback
from gids.models import Gesprek
from gids.tests.hulp import NepMistral
from inhoud.models import Oefenvraag, Woord
from kern.tests.scenario import browserfouten, link_uit_laatste_mail, log_in, schone_limieten
from leerpad.models import VersAfgerond, Voortgang
from leerpad.tests.hulp import maak_vers
from meldingen.models import Uitgaand
from oefenen.models import Leerkaart, Poging
from reciteren.models import Logregel
from reflecties.models import Reflectie

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")  # Playwright heeft een eigen event-loop

pytestmark = [pytest.mark.browser, pytest.mark.django_db(transaction=True)]
__all__ = ["browserfouten", "schone_limieten"]  # fixtures uit scenario.py

STUDENT = "student@voorbeeld.test"


@pytest.mark.eis("FR-ACC-01", "FR-ACC-02", "FR-ACC-03", "FR-ACC-04")
def test_s01_aanmelden_bevestigen_en_inloggen(page, live_server, browserfouten):
    wachtwoord = secrets.token_urlsafe(16)
    page.goto(f"{live_server.url}/", wait_until="networkidle")
    page.click("main >> text=Aanmelden")
    page.fill("#id_naam", "Sita")
    page.fill("#id_email", "sita@voorbeeld.test")
    page.fill("#id_wachtwoord", wachtwoord)
    page.select_option("#id_herkomst", index=1)
    page.check("#id_leeftijd")
    page.check("#id_toestemming")
    page.click("button[type=submit]")
    page.wait_for_url(f"{live_server.url}/aanmelden/verstuurd/")
    # Nog niet bevestigd: inloggen lukt niet.
    log_in(page, live_server.url, "sita@voorbeeld.test", wachtwoord)
    page.wait_for_selector(".melding--fout")
    page.goto(f"{live_server.url}{link_uit_laatste_mail('bevestigen')}", wait_until="networkidle")
    page.click("button[type=submit]")  # Bevestig mijn e-mailadres
    page.wait_for_load_state("networkidle")
    log_in(page, live_server.url, "sita@voorbeeld.test", wachtwoord)
    page.wait_for_url(f"{live_server.url}/pad/")
    assert Gebruiker.objects.get(email="sita@voorbeeld.test").email_bevestigd is not None
    assert browserfouten == []


@pytest.mark.eis("FR-ACC-05", "SEC-AUT-06")
def test_s02_wachtwoord_vergeten_en_een_nieuw_kiezen(page, live_server, browserfouten):
    maak()
    nieuw = secrets.token_urlsafe(16)
    page.goto(f"{live_server.url}/inloggen/", wait_until="networkidle")
    page.click("text=Wachtwoord vergeten?")
    page.fill("#id_email", STUDENT)
    page.click("button[type=submit]")
    page.wait_for_load_state("networkidle")
    herstel = link_uit_laatste_mail("wachtwoord_herstel")
    page.goto(f"{live_server.url}{herstel}", wait_until="networkidle")
    page.fill("#id_wachtwoord", nieuw)
    page.click("button[type=submit]")
    page.wait_for_url(f"{live_server.url}/inloggen/?gewijzigd")
    log_in(page, live_server.url, STUDENT, WACHTWOORD)  # het oude werkt niet meer
    page.wait_for_selector(".melding--fout")
    log_in(page, live_server.url, STUDENT, nieuw)
    page.wait_for_url(f"{live_server.url}/pad/")
    assert browserfouten == []


@pytest.mark.eis("FR-ACC-04", "FR-ACC-06", "SEC-SES-05")
def test_s03_fout_wachtwoord_uitloggen_en_daarna_dicht(page, live_server, browserfouten):
    maak()
    log_in(page, live_server.url, STUDENT, secrets.token_urlsafe(16))
    assert STUDENT not in page.inner_text(".melding--fout")  # verraadt niets over het account
    log_in(page, live_server.url, STUDENT)
    page.wait_for_url(f"{live_server.url}/pad/")
    page.click("button:has-text('Uitloggen')")
    page.wait_for_load_state("networkidle")
    page.goto(f"{live_server.url}/pad/", wait_until="networkidle")
    assert "/inloggen/" in page.url
    assert browserfouten == []


@pytest.mark.eis("FR-PAD-01", "FR-VRS-02", "FR-VRS-03", "FR-VRS-07")
def test_s04_van_pad_naar_vers_lagen_lezen_en_afronden(page, live_server, browserfouten):
    student = maak()
    maak_vers("D1", 1, 1, "jaya hanumāna jñāna guna sāgara")
    maak_vers("D2", 2, 1)
    log_in(page, live_server.url, STUDENT)
    page.wait_for_url(f"{live_server.url}/pad/")
    page.click("a[href='/pad/station/1/']")
    page.wait_for_url(f"{live_server.url}/pad/station/1/")
    assert "Nog niet afgerond" in page.inner_text("main")
    page.click("a[href='/vers/D1/']")
    page.wait_for_url(f"{live_server.url}/vers/D1/")
    page.click("#chip-woord")
    page.wait_for_selector("#chip-woord[aria-current=true]")
    page.click("button:has-text('Vers afgerond')")
    page.wait_for_selector("text=Je hebt dit vers afgerond.")
    assert VersAfgerond.objects.filter(gebruiker=student, vers__code="D1").exists()
    assert Voortgang.objects.filter(gebruiker=student, vers__code="D1", soort="woord").exists()
    page.goto(f"{live_server.url}/pad/station/1/", wait_until="networkidle")
    station = page.inner_text("main")
    assert "Doha 1\nAfgerond" in station and "Doha 2\nNog niet afgerond" in station
    assert browserfouten == []


@pytest.mark.eis("FR-REF-01", "FR-REF-04", "FR-REF-05", "FR-VRS-06")
def test_s05_reflectie_schrijven_wijzigen_en_verwijderen(page, live_server, browserfouten):
    student = maak()
    maak_vers("D1", 1, 1)
    log_in(page, live_server.url, STUDENT, naar="/vers/D1/laag/stilte/")
    page.wait_for_url(f"{live_server.url}/vers/D1/laag/stilte/")
    page.fill("#id_tekst", "Wat betekent kracht voor mij?")
    page.click("button:has-text('Reflectie opslaan')")
    page.wait_for_selector("text=Je reflectie is opgeslagen.")
    page.goto(f"{live_server.url}/reflecties/", wait_until="networkidle")
    assert "Wat betekent kracht voor mij?" in page.inner_text("main")
    assert "Privé" in page.inner_text("main")
    page.click("a:has-text('Wijzigen')")
    page.fill("#id_tekst", "Kracht is rustig blijven.")
    page.click("button:has-text('Reflectie opslaan')")
    page.wait_for_selector("text=Je reflectie is gewijzigd.")
    assert Reflectie.objects.get(gebruiker=student).tekst == "Kracht is rustig blijven."
    page.click("a:has-text('Verwijderen')")
    page.click("button:has-text('Ja, verwijderen')")
    page.wait_for_selector("text=Je reflectie is verwijderd.")
    assert not Reflectie.objects.filter(gebruiker=student).exists()
    assert browserfouten == []


@pytest.mark.eis("FR-REF-02", "FR-REF-03", "FR-MAIL-03")
def test_s06_reflectie_delen_met_de_leraar_en_weer_prive(page, live_server, browserfouten):
    leraar = maak("rama@voorbeeld.test", rol="leraar")
    student = maak()
    Gebruiker.objects.filter(pk=student.pk).update(begeleider=leraar)
    reflectie = Reflectie.objects.create(
        gebruiker=student, vers=maak_vers("D1", 1, 1), tekst="Mijn geheime gedachte."
    )
    log_in(page, live_server.url, STUDENT, naar="/reflecties/")
    page.wait_for_url(f"{live_server.url}/reflecties/")
    page.click("button:has-text('Deel met leraar')")
    page.wait_for_selector("text=Je reflectie is gedeeld met je leraar.")
    mail = Uitgaand.objects.get(sjabloon="reflectie_gedeeld")
    assert mail.aan == "rama@voorbeeld.test"
    assert "Mijn geheime gedachte." not in mail.tekst  # nooit de inhoud in een mail
    page.click("button:has-text('Niet meer delen')")
    page.wait_for_selector("text=Je reflectie is weer privé.")
    reflectie.refresh_from_db()
    assert not reflectie.gedeeld
    assert browserfouten == []


@pytest.mark.eis("FR-OEF-01", "FR-OEF-02", "FR-OEF-03")
def test_s07_oefenen_twee_keer_met_score(page, live_server, browserfouten):
    student = maak()
    Oefenvraag.objects.create(
        station=1,
        nummer=1,
        vraag="Wie is de zoon van de wind?",
        opties=["Hanuman", "Rama"],
        juist=0,
    )
    log_in(page, live_server.url, STUDENT, naar="/oefenen/station/1/")
    page.wait_for_url(f"{live_server.url}/oefenen/station/1/")
    # Eerst fout, dan opnieuw en goed.
    for knop, keuze, uitslag in (
        ("Begin met oefenen", "1", "Niet goed"),
        ("Opnieuw oefenen", "0", "Goed"),
    ):
        page.click(f"text={knop}")
        page.check(f"input[type=radio][value='{keuze}']")
        page.click("text=Controleer je antwoord")
        page.wait_for_selector("#uitleg-kop")
        assert uitslag in page.inner_text("main")
        page.click("text=Bekijk je score")
        page.wait_for_selector(".scores")
    assert Poging.objects.filter(gebruiker=student).count() == 2
    scores = page.inner_text(".scores")  # laatste en beste: allebei 1 van 1
    assert "Laatste score" in scores and "Beste score" in scores
    assert browserfouten == []


@pytest.mark.eis("FR-WRD-01", "FR-WRD-02")
def test_s08_woordenlijst_zoeken_en_leerkaart_markeren(page, live_server, browserfouten):
    student = maak()
    Woord.objects.create(woord="Śrī", devanagari="श्री", betekenis="eerbiedig, heilig")
    Woord.objects.create(woord="Guru", betekenis="leermeester")
    log_in(page, live_server.url, STUDENT, naar="/woordenlijst/")
    page.wait_for_url(f"{live_server.url}/woordenlijst/")
    page.fill("#zoek", "sri")
    page.click("button:has-text('Zoeken')")
    page.wait_for_url("**/woordenlijst/?q=sri")
    lijst = page.inner_text("main")
    assert "eerbiedig" in lijst and "leermeester" not in lijst
    page.goto(f"{live_server.url}/woordenlijst/kaarten/", wait_until="networkidle")
    page.click("summary")
    page.click("button:has-text('Ken ik')")
    page.wait_for_load_state("networkidle")
    assert Leerkaart.objects.filter(gebruiker=student, status="ken_ik").count() == 1
    assert browserfouten == []


@pytest.mark.eis("FR-REC-01", "FR-REC-02")
def test_s09_reciteren_in_het_logboek_zetten(page, live_server, browserfouten):
    student = maak()
    maak_vers("D1", 1, 1, "jaya hanumāna jñāna guna sāgara")
    log_in(page, live_server.url, STUDENT, naar="/reciteren/")
    page.wait_for_url(f"{live_server.url}/reciteren/")
    assert "jaya hanumāna" in page.inner_text("main")
    page.fill("#id_aantal", "0")  # ongeldig: foutmelding, niets opgeslagen
    page.click("button:has-text('Opslaan')")
    page.wait_for_selector(".melding--fout")
    page.fill("#id_aantal", "3")
    page.fill("#id_notitie", "Na het ontbijt")
    page.click("button:has-text('Opslaan')")
    page.wait_for_selector(".logboek li")
    assert "Na het ontbijt" in page.inner_text(".logboek")
    assert Logregel.objects.get(gebruiker=student).aantal == 3
    assert browserfouten == []


@pytest.mark.eis("FR-GDS-01", "FR-GDS-02", "FR-GDS-06", "FR-PRV-04")
def test_s10_gids_vragen_en_toestemming_intrekken(
    page, live_server, browserfouten, monkeypatch, settings
):
    settings.MISTRAL_API_KEY = secrets.token_urlsafe(24)
    monkeypatch.setattr(httpx, "post", NepMistral())  # nooit een echte aanroep naar Mistral
    student = maak()
    maak_vers("D1", 1, 1)
    log_in(page, live_server.url, STUDENT, naar="/vers/D1/gids/")
    page.wait_for_url(f"{live_server.url}/vers/D1/gids/")
    page.click("text=Ik geef toestemming")
    page.fill("#id_vraag", "Waarom heet hij Hanuman?")
    page.click("text=Vraag stellen")
    page.wait_for_selector(".bericht--gids")
    assert Gesprek.objects.filter(gebruiker=student).exists()
    page.goto(f"{live_server.url}/account/", wait_until="networkidle")
    page.check("#id_gids_wissen")
    page.click("button:has-text('Toestemming intrekken')")
    page.wait_for_load_state("networkidle")
    student.refresh_from_db()
    assert student.gids_toestemming_op is None
    assert not Gesprek.objects.filter(gebruiker=student).exists()
    assert browserfouten == []


@pytest.mark.eis("FR-FBK-01", "FR-MAIL-03")
def test_s11_feedback_geven_bij_een_vers(page, live_server, browserfouten):
    maak("loes@voorbeeld.test", rol="beheerder")
    student = maak()
    maak_vers("D1", 1, 1)
    log_in(page, live_server.url, STUDENT, naar="/vers/D1/")
    page.wait_for_url(f"{live_server.url}/vers/D1/")
    page.click("text=Geef feedback")
    page.fill("#id_tekst", "De uitspraak van regel twee is lastig.")
    page.click("main button[type=submit]")
    page.wait_for_selector(".melding--goed")
    assert Feedback.objects.get(gebruiker=student).vers.code == "D1"
    mail = Uitgaand.objects.get(sjabloon="nieuwe_feedback")
    assert "regel twee" not in mail.tekst
    assert browserfouten == []


@pytest.mark.eis("FR-PAD-03", "FR-OPD-02", "FR-OPD-04")
def test_s12_opdracht_op_mijn_pad_bekijken_en_afronden(page, live_server, browserfouten):
    student = maak()
    d1 = maak_vers("D1", 1, 1)
    opdracht = Opdracht.objects.create(
        student=student, vers=d1, toelichting="Zing dit vers drie keer.", streefdatum="2026-12-20"
    )
    log_in(page, live_server.url, STUDENT)
    page.wait_for_url(f"{live_server.url}/pad/")
    kaart = page.inner_text(".opdracht")
    assert "Zing dit vers drie keer." in kaart and "20 december" in kaart
    page.click("text=Bekijk de opdracht")
    page.wait_for_url(f"{live_server.url}/berichten/#opdracht-{opdracht.pk}")
    page.click("button:has-text('Markeer als afgerond')")
    page.wait_for_selector("button:has-text('Toch nog niet afgerond')")
    opdracht.refresh_from_db()
    assert opdracht.afgerond_op is not None
    page.goto(f"{live_server.url}/pad/", wait_until="networkidle")
    assert page.locator(".opdracht").count() == 0  # afgerond: niet meer bovenaan
    assert browserfouten == []


@pytest.mark.eis("FR-ACC-07", "SEC-AUT-08")
def test_s13_naam_en_wachtwoord_wijzigen(page, live_server, browserfouten):
    student = maak()
    nieuw = secrets.token_urlsafe(16)
    log_in(page, live_server.url, STUDENT, naar="/account/")
    page.wait_for_url(f"{live_server.url}/account/")
    page.fill("#id_naam", "Sita Devi")
    page.click("button:has-text('Naam opslaan')")
    page.wait_for_load_state("networkidle")
    student.refresh_from_db()
    assert student.naam == "Sita Devi"
    page.fill("#id_ww_huidig", WACHTWOORD)
    page.fill("#id_ww_wachtwoord", nieuw)
    page.click("button:has-text('Wachtwoord wijzigen')")
    page.wait_for_load_state("networkidle")
    assert Uitgaand.objects.filter(sjabloon="wachtwoord_gewijzigd").exists()
    page.context.clear_cookies()
    log_in(page, live_server.url, STUDENT, nieuw)
    page.wait_for_url(f"{live_server.url}/pad/")
    assert browserfouten == []


@pytest.mark.eis("FR-PRV-01", "FR-PRV-02")
def test_s14_gegevens_downloaden_en_account_verwijderen(page, live_server, browserfouten):
    student = maak()
    Reflectie.objects.create(gebruiker=student, vers=maak_vers("D1", 1, 1), tekst="Over de ring.")
    log_in(page, live_server.url, STUDENT, naar="/account/gegevens/")
    page.wait_for_url(f"{live_server.url}/account/gegevens/")
    assert "Over de ring." in page.inner_text("main")
    with page.expect_download() as download:
        page.click("text=Download als bestand (JSON)")
    inhoud = json.loads(Path(download.value.path()).read_text(encoding="utf-8"))
    assert "Over de ring." in json.dumps(inhoud, ensure_ascii=False)
    page.goto(f"{live_server.url}/account/verwijderen/", wait_until="networkidle")
    page.fill("#id_wachtwoord", WACHTWOORD)
    page.click("button:has-text('Mijn account voorgoed verwijderen')")
    page.wait_for_selector("text=Je account en al je gegevens zijn verwijderd.")
    assert not Gebruiker.objects.filter(pk=student.pk).exists()
    log_in(page, live_server.url, STUDENT)
    page.wait_for_selector(".melding--fout")
    assert browserfouten == []


@pytest.mark.eis("SEC-TOE-02", "SEC-TOE-03", "FR-LER-08")
def test_s15_student_komt_niet_bij_leraarsschermen_of_andermans_reflectie(page, live_server):
    maak()
    ander = maak("urmila@voorbeeld.test")
    vreemd = Reflectie.objects.create(
        gebruiker=ander, vers=maak_vers("D1", 1, 1), tekst="Van Urmila.", gedeeld=True
    )
    log_in(page, live_server.url, STUDENT)
    page.wait_for_url(f"{live_server.url}/pad/")
    for adres in (
        "/leraar/",
        f"/leraar/student/{ander.kenmerk}/",
        "/leraar/feedback/",
        "/leraar/aanmeldingen/",
        f"/reflecties/{vreemd.pk}/wijzigen/",
    ):
        antwoord = page.goto(f"{live_server.url}{adres}")
        assert antwoord.status == 404, adres
        assert "Van Urmila." not in page.content()
