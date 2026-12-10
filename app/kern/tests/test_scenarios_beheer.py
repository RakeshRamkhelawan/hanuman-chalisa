"""Gebruiksscenario's van de beheerpagina in Chromium (#166, ADR 0041): Loes nodigt uit, de
uitgenodigde maakt het account af in een eigen browser, en Loes regelt accounts. Elk scherm
gaat ook door axe-core, op 320 en 1280 pixels breed."""

import os
import secrets

import pytest
from axe_playwright_python.sync_playwright import Axe
from django_otp.plugins.otp_totp.models import TOTPDevice

from accounts.models import Gebruiker, Uitnodiging
from accounts.tests.test_inloggen import maak
from kern.tests.scenario import (
    browserfouten,
    link_uit_laatste_mail,
    log_in,
    log_in_met_code,
    schone_limieten,
)
from meldingen.models import Uitgaand

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")  # Playwright heeft een eigen event-loop

pytestmark = [pytest.mark.browser, pytest.mark.django_db(transaction=True)]
__all__ = ["browserfouten", "schone_limieten"]  # fixtures uit scenario.py


@pytest.fixture
def loes(db) -> TOTPDevice:
    beheerder = maak("loes@voorbeeld.test", rol="beheerder")
    Gebruiker.objects.filter(pk=beheerder.pk).update(naam="Loes")
    return TOTPDevice.objects.create(user=beheerder, name="telefoon", confirmed=True)


@pytest.fixture
def anderepagina(browser):
    context = browser.new_context()
    yield context.new_page()
    context.close()


def _leraar(email: str, naam: str) -> Gebruiker:
    leraar = maak(email, rol="leraar")
    Gebruiker.objects.filter(pk=leraar.pk).update(naam=naam)
    return Gebruiker.objects.get(pk=leraar.pk)


def _ernstig(page) -> list[str]:
    fouten = []
    for breedte in (320, 1280):
        page.set_viewport_size({"width": breedte, "height": 800})
        fouten += [
            f"{page.url} {v['id']}"
            for v in Axe().run(page).response["violations"]
            if v["impact"] in ("serious", "critical")
        ]
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    return fouten


def _naar_beheer(page, basis: str, loes: TOTPDevice) -> None:
    log_in_met_code(page, basis, loes)
    page.wait_for_url(lambda adres: "/inloggen/" not in adres)
    page.goto(f"{basis}/leraar/", wait_until="networkidle")
    page.click(".zijmenu >> text=Beheer")
    page.wait_for_url(f"{basis}/leraar/beheer/")


@pytest.mark.eis("FR-LER-09", "FR-ACC-02", "NFR-GBR-03")
def test_b01_student_uitnodigen_en_de_student_maakt_het_account_af(
    page, anderepagina, live_server, loes, browserfouten
):
    rama = _leraar("rama@voorbeeld.test", "Rama")
    _naar_beheer(page, live_server.url, loes)
    fouten = _ernstig(page)
    page.fill("#id_naam", "Anjana")
    page.fill("#id_email", "anjana@voorbeeld.test")
    page.select_option("#id_rol", value="student")
    page.select_option("#id_begeleider", value=str(rama.pk))
    page.click("button:has-text('Uitnodiging versturen')")
    page.wait_for_selector("text=De uitnodiging is verstuurd.")
    kaart = page.inner_text(f"#uitnodiging-{Uitnodiging.objects.get().pk}")
    assert "anjana@voorbeeld.test" in kaart and "Rama" in kaart
    # De student opent de link in een eigen browser en maakt het account af.
    wachtwoord = secrets.token_urlsafe(16)
    anderepagina.goto(
        f"{live_server.url}{link_uit_laatste_mail('uitnodiging')}", wait_until="networkidle"
    )
    fouten += _ernstig(anderepagina)
    assert "Welkom, Anjana." in anderepagina.inner_text("main")
    anderepagina.fill("#id_wachtwoord", wachtwoord)
    anderepagina.select_option("#id_herkomst", value="tempel")
    anderepagina.check("#id_leeftijd")
    anderepagina.check("#id_toestemming")
    anderepagina.click("button:has-text('Account afmaken')")
    anderepagina.wait_for_url(f"{live_server.url}/inloggen/?bevestigd")
    log_in(anderepagina, live_server.url, "anjana@voorbeeld.test", wachtwoord)
    anderepagina.wait_for_url(f"{live_server.url}/pad/")
    # Loes ziet de student nu bij de studenten, met Rama als leraar.
    page.reload(wait_until="networkidle")
    assert "Geen openstaande uitnodigingen." in page.inner_text("main")
    rij = page.inner_text("#kop-studenten + .tabel")
    assert "Anjana" in rij and "Rama" in rij
    assert fouten == [] and browserfouten == []


@pytest.mark.eis("FR-LER-09", "FR-LER-10", "FR-ACC-10")
def test_b02_leraar_uitnodigen_opnieuw_sturen_en_intrekken(
    page, anderepagina, live_server, loes, browserfouten
):
    _naar_beheer(page, live_server.url, loes)
    page.fill("#id_naam", "Bharata")
    page.fill("#id_email", "bharata@voorbeeld.test")
    page.select_option("#id_rol", value="leraar")
    page.click("button:has-text('Uitnodiging versturen')")
    page.wait_for_selector("text=De uitnodiging is verstuurd.")
    assert Uitgaand.objects.get(sjabloon="leraar_uitgenodigd").aan == "loes@voorbeeld.test"
    eerste = link_uit_laatste_mail("uitnodiging")
    page.click("button:has-text('Opnieuw sturen')")
    page.wait_for_selector("text=Er is een nieuwe link verstuurd; de vorige werkt niet meer.")
    anderepagina.goto(f"{live_server.url}{eerste}", wait_until="networkidle")
    assert "Deze link werkt niet meer" in anderepagina.inner_text("main")
    page.click("button:has-text('Intrekken')")
    page.wait_for_selector("text=De uitnodiging is ingetrokken.")
    anderepagina.goto(
        f"{live_server.url}{link_uit_laatste_mail('uitnodiging')}", wait_until="networkidle"
    )
    assert "Deze link werkt niet meer" in anderepagina.inner_text("main")
    assert not Uitnodiging.objects.exists()
    assert browserfouten == []


@pytest.mark.eis("FR-LER-10", "FR-LER-11", "FR-LER-12")
def test_b03_naam_wijzigen_leraar_laten_stoppen_en_verwijderen(
    page, live_server, loes, browserfouten
):
    rama = _leraar("rama@voorbeeld.test", "Rama")
    sita = maak("sita@voorbeeld.test")
    Gebruiker.objects.filter(pk=sita.pk).update(begeleider=rama)
    _naar_beheer(page, live_server.url, loes)
    # Naam van Sita wijzigen.
    page.click("#kop-studenten + .tabel >> text=Sita")
    page.wait_for_url(f"{live_server.url}/leraar/beheer/{sita.kenmerk}/")
    fouten = _ernstig(page)
    page.fill("#g_naam", "Sita Devi")
    page.click("button:has-text('Gegevens opslaan')")
    page.wait_for_selector(".melding--goed")
    assert Gebruiker.objects.get(pk=sita.pk).naam == "Sita Devi"
    # Rama laten stoppen: Sita gaat naar Loes.
    page.goto(f"{live_server.url}/leraar/beheer/{rama.kenmerk}/", wait_until="networkidle")
    page.click("button:has-text('Laten stoppen')")
    page.wait_for_selector("text=Deze leraar is gestopt en is nu een gewone gebruiker.")
    assert Gebruiker.objects.get(pk=rama.pk).rol == "student"
    assert Gebruiker.objects.get(pk=sita.pk).begeleider is None
    # Rama verwijderen, na de bevestiging.
    page.click("a:has-text('Account verwijderen')")
    page.wait_for_url(f"{live_server.url}/leraar/beheer/{rama.kenmerk}/verwijderen/")
    fouten += _ernstig(page)
    page.click("button:has-text('Ja, verwijderen')")
    page.wait_for_selector("text=Het account is verwijderd.")
    assert not Gebruiker.objects.filter(pk=rama.pk).exists()
    assert fouten == [] and browserfouten == []


@pytest.mark.eis("FR-LER-13", "FR-LER-14", "NFR-GBR-03")
def test_b04_vanaf_het_leerpad_naar_het_dashboard(page, live_server, loes, browserfouten):
    maak("sita@voorbeeld.test")
    log_in_met_code(page, live_server.url, loes)
    page.wait_for_url(f"{live_server.url}/pad/")
    page.click(".navigatie >> text=Leraar")
    page.wait_for_url(f"{live_server.url}/leraar/dashboard/")
    fouten = _ernstig(page)
    assert "Voortgang per station" in page.inner_text("main")
    assert "Er is nog geen back-up vastgelegd." in page.inner_text("main")
    page.click(".zijmenu >> text=Studenten")
    page.wait_for_url(f"{live_server.url}/leraar/")
    page.click(".zijmenu >> text=Dashboard")
    page.wait_for_url(f"{live_server.url}/leraar/dashboard/")
    assert fouten == [] and browserfouten == []
