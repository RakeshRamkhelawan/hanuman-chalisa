"""Browsertests met Playwright en axe-core (P17). Draaien met `make toegankelijkheid`."""

import os
import secrets

import httpx
import pytest
from axe_playwright_python.sync_playwright import Axe
from django.utils import timezone
from django_otp.plugins.otp_totp.models import TOTPDevice

from accounts.models import Gebruiker
from accounts.tests.test_inloggen import WACHTWOORD, maak
from accounts.tests.test_tweestap import code
from begeleiding.models import Opdracht, Reactie
from feedback.models import Feedback
from gids.tests.hulp import NepMistral
from inhoud.models import Oefenvraag, Vers, Woord
from kennis.models import Document
from leerpad.models import Voortgang
from leerpad.tests.hulp import maak_vers
from reflecties.models import Reflectie

# Playwright draait een eigen event-loop; Django weigert dan databasewerk zonder deze vlag.
os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

pytestmark = [pytest.mark.browser, pytest.mark.django_db(transaction=True)]


@pytest.fixture
def voorbeeld(page, live_server):
    verzoeken: list[str] = []
    page.on("request", lambda verzoek: verzoeken.append(verzoek.url))
    page.goto(f"{live_server.url}/voorbeeld", wait_until="networkidle")
    page.evaluate("document.fonts.ready")
    return page, verzoeken, live_server.url


@pytest.mark.eis("SEC-HDR-05", "NFR-PRV-03")
def test_alles_komt_van_de_eigen_site(voorbeeld):
    _, verzoeken, adres = voorbeeld
    assert verzoeken
    assert [url for url in verzoeken if not url.startswith(adres)] == []


@pytest.mark.eis("SEC-HDR-02")
def test_geen_meldingen_van_de_csp(page, live_server):
    meldingen: list[str] = []
    page.on("console", lambda m: meldingen.append(m.text) if m.type == "error" else None)
    page.goto(f"{live_server.url}/voorbeeld", wait_until="networkidle")
    assert page.evaluate("document.fonts.ready.then(() => document.fonts.status)") == "loaded"
    assert meldingen == []


@pytest.mark.eis("SEC-HDR-02", "SEC-TOE-04")
def beheerder_met_tweestap() -> TOTPDevice:
    """Zonder tweestap ziet ook de beheerder geen leraarsschermen en geen beheer (#55, H2)."""
    gebruiker = maak("loes@voorbeeld.test", rol="beheerder")
    return TOTPDevice.objects.create(user=gebruiker, name="telefoon", confirmed=True)


def log_in_met_code(page, apparaat: TOTPDevice) -> None:
    page.fill("#id_email", "loes@voorbeeld.test")
    page.fill("#id_wachtwoord", WACHTWOORD)
    page.click("button[type=submit]")
    page.wait_for_selector("#id_code")
    page.fill("#id_code", code(apparaat))
    page.click("button[type=submit]")


def test_beheerscherm_zonder_meldingen_van_de_csp(page, live_server, beheer_pad):
    apparaat = beheerder_met_tweestap()
    vers = Vers.objects.create(
        code="1", volgorde=3, station=1, devanagari="श्री", transliteratie="śrī", vertaling="eer"
    )
    Oefenvraag.objects.create(station=1, nummer=1, vraag="Wie?", opties=["a", "b", "c"], juist=0)
    meldingen: list[str] = []
    page.on("console", lambda m: meldingen.append(m.text) if m.type == "error" else None)
    page.goto(f"{live_server.url}/inloggen/?next={beheer_pad}")
    log_in_met_code(page, apparaat)
    page.wait_for_selector("#id_wachtwoord")
    page.fill("#id_wachtwoord", WACHTWOORD)  # de bevestigingspagina
    page.click("button[type=submit]")
    page.wait_for_url(f"{live_server.url}{beheer_pad}")
    for adres in ("", "inhoud/vers/", f"inhoud/vers/{vers.pk}/change/", "inhoud/oefenvraag/add/"):
        page.goto(f"{live_server.url}{beheer_pad}{adres}", wait_until="networkidle")
        assert page.locator("#content").count() == 1, adres
    # Geen CSP: Chromium schaft het unload-event af, en RelatedObjectLookups.js van Django-admin
    # gebruikt het nog om pop-ups te sluiten. Onschuldig; verdwijnt met een nieuwere Django.
    unload = "Permissions policy violation: unload is not allowed in this document."
    assert [m for m in meldingen if m != unload] == []


@pytest.mark.eis("NFR-PRV-03")
def test_eigen_lettertypen_zijn_geladen(voorbeeld):
    page, verzoeken, _ = voorbeeld
    geladen = page.evaluate(
        "[...document.fonts].filter(f => f.status === 'loaded')"
        ".map(f => f.family.replaceAll('\"', ''))"
    )
    assert {"Cormorant Garamond", "Source Serif 4", "Noto Serif Devanagari"} <= set(geladen)
    assert any(url.endswith(".woff2") for url in verzoeken)


@pytest.mark.eis("NFR-GBR-03")
def test_axe_vindt_geen_ernstige_fouten(voorbeeld):
    page, _, _ = voorbeeld
    fouten = [
        f"{v['id']}: {v['help']}"
        for v in Axe().run(page).response["violations"]
        if v["impact"] in ("serious", "critical")
    ]
    assert fouten == []


@pytest.mark.eis("NFR-GBR-03")
def test_focus_is_zichtbaar(voorbeeld):
    page, _, _ = voorbeeld
    page.keyboard.press("Tab")
    focus = page.evaluate(
        "(() => { const s = getComputedStyle(document.activeElement);"
        " return [document.activeElement.className, s.outlineStyle, s.outlineWidth]; })()"
    )
    assert focus == ["overslaan", "solid", "3px"]


@pytest.mark.eis("NFR-GBR-03")
def test_geen_beweging_bij_verminderde_beweging(voorbeeld):
    page, _, _ = voorbeeld
    duur = "getComputedStyle(document.querySelector('.chip')).transitionDuration"
    assert page.evaluate(duur) != "0s"
    page.emulate_media(reduced_motion="reduce")
    assert page.evaluate(duur) == "0s"


@pytest.mark.eis("NFR-GBR-03")
@pytest.mark.parametrize("breedte", [320, 375, 768, 1280])
def test_geen_horizontaal_scrollen(voorbeeld, breedte):
    page, _, _ = voorbeeld
    page.set_viewport_size({"width": breedte, "height": 800})
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


@pytest.mark.eis("SEC-HDR-02", "NFR-GBR-03", "FR-OPN-01", "FR-OPN-02")
@pytest.mark.parametrize(
    "adres", ["/", "/aanmelden/", "/privacy/", "/voorwaarden/", "/toegankelijkheid/"]
)
def test_openbare_paginas_zonder_csp_meldingen_en_ernstige_fouten(page, live_server, adres):
    meldingen: list[str] = []
    page.on("console", lambda m: meldingen.append(m.text) if m.type == "error" else None)
    page.set_viewport_size({"width": 320, "height": 800})
    page.goto(f"{live_server.url}{adres}", wait_until="networkidle")
    fouten = [
        f"{v['id']}: {v['help']}"
        for v in Axe().run(page).response["violations"]
        if v["impact"] in ("serious", "critical")
    ]
    assert fouten == [] and meldingen == []
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


@pytest.mark.eis("VND-TEC-09")
@pytest.mark.parametrize(
    "adres", ["/", "/aanmelden/", "/privacy/", "/voorwaarden/", "/toegankelijkheid/"]
)
def test_openbare_paginas_blijven_leesbaar_zonder_javascript(browser, live_server, adres):
    """VND-TEC-09, NFR-GBR-06: de publieke pagina's zijn gewone, server-gerenderde Django-
    templates zonder client-script dat inhoud toevoegt; dit blijft zo met JavaScript uit."""
    context = browser.new_context(java_script_enabled=False)
    pagina = context.new_page()
    pagina.goto(f"{live_server.url}{adres}")
    assert pagina.locator("main#inhoud").inner_text().strip() != ""
    context.close()


@pytest.mark.eis("NFR-GBR-03")
def test_inlogscherm_met_foutmelding_zonder_ernstige_fouten(page, live_server):
    page.goto(f"{live_server.url}/inloggen/", wait_until="networkidle")
    page.fill("#id_email", "niemand@voorbeeld.test")
    page.fill("#id_wachtwoord", secrets.token_urlsafe(16))
    page.click("button[type=submit]")
    page.wait_for_selector(".melding--fout")
    fouten = [
        f"{v['id']}: {v['help']}"
        for v in Axe().run(page).response["violations"]
        if v["impact"] in ("serious", "critical")
    ]
    assert fouten == []


@pytest.mark.eis("NFR-GBR-03")
def test_aanmeldscherm_met_foutmeldingen_zonder_ernstige_fouten(page, live_server):
    page.goto(f"{live_server.url}/aanmelden/", wait_until="networkidle")
    page.fill("#id_naam", "Sita")
    page.fill("#id_wachtwoord", "kort")
    page.click("button[type=submit]")
    page.wait_for_selector(".melding--fout")
    fouten = [
        f"{v['id']}: {v['help']}"
        for v in Axe().run(page).response["violations"]
        if v["impact"] in ("serious", "critical")
    ]
    assert fouten == []


@pytest.mark.eis("SEC-HDR-02", "NFR-GBR-03", "FR-ACC-08")
def test_tweestapschermen_zonder_csp_meldingen_en_ernstige_fouten(page, live_server):
    meldingen: list[str] = []
    page.on("console", lambda m: meldingen.append(m.text) if m.type == "error" else None)
    fouten: list[str] = []

    def axe() -> None:
        fouten.extend(
            f"{page.url} {v['id']}: {v['help']}"
            for v in Axe().run(page).response["violations"]
            if v["impact"] in ("serious", "critical")
        )

    def log_in() -> None:
        page.goto(f"{live_server.url}/inloggen/", wait_until="networkidle")
        page.fill("#id_email", "student@voorbeeld.test")
        page.fill("#id_wachtwoord", WACHTWOORD)
        page.click("button[type=submit]")

    maak()
    log_in()
    page.goto(f"{live_server.url}/account/tweestap/", wait_until="networkidle")
    assert page.locator("svg.qr").bounding_box()["width"] >= 150
    axe()
    page.fill("#id_code", code(TOTPDevice.objects.get()))
    page.fill("#id_wachtwoord", WACHTWOORD)  # ASVS V7.5.1 (#152)
    page.click("button[type=submit]")
    page.wait_for_selector(".herstelcodes")
    axe()
    page.goto(f"{live_server.url}/pad/", wait_until="networkidle")
    page.click("text=Uitloggen")
    log_in()
    page.wait_for_url("**/inloggen/code/")
    page.fill("#id_code", "abcdef")
    page.click("button[type=submit]")
    page.wait_for_selector(".melding--fout")
    axe()
    assert fouten == [] and meldingen == []


@pytest.mark.eis("SEC-HDR-02", "NFR-GBR-03", "FR-ACC-07")
def test_mijn_account_met_foutmeldingen_zonder_csp_meldingen_en_ernstige_fouten(page, live_server):
    meldingen: list[str] = []
    page.on("console", lambda m: meldingen.append(m.text) if m.type == "error" else None)
    maak()
    page.set_viewport_size({"width": 320, "height": 800})
    page.goto(f"{live_server.url}/inloggen/?next=/account/", wait_until="networkidle")
    page.fill("#id_email", "student@voorbeeld.test")
    page.fill("#id_wachtwoord", WACHTWOORD)
    page.click("button[type=submit]")
    page.wait_for_url("**/account/")
    page.fill("#id_ww_huidig", secrets.token_urlsafe(16))
    page.fill("#id_ww_wachtwoord", "kort")
    page.click("text=Wachtwoord wijzigen")
    page.wait_for_selector(".melding--fout")
    fouten = [
        f"{v['id']}: {v['help']}"
        for v in Axe().run(page).response["violations"]
        if v["impact"] in ("serious", "critical")
    ]
    assert fouten == [] and meldingen == []
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


@pytest.mark.eis("SEC-HDR-02", "NFR-GBR-03", "FR-PRV-01", "FR-PRV-02")
def test_gegevens_en_verwijderen_zonder_csp_meldingen_en_ernstige_fouten(page, live_server):
    meldingen: list[str] = []
    page.on("console", lambda m: meldingen.append(m.text) if m.type == "error" else None)
    fouten: list[str] = []
    student = maak()
    Reflectie.objects.create(gebruiker=student, vers=maak_vers("D1", 1, 1), tekst="Over de ring.")
    page.set_viewport_size({"width": 320, "height": 800})
    page.goto(f"{live_server.url}/inloggen/?next=/account/gegevens/", wait_until="networkidle")
    page.fill("#id_email", "student@voorbeeld.test")
    page.fill("#id_wachtwoord", WACHTWOORD)
    page.click("button[type=submit]")
    page.wait_for_url("**/account/gegevens/")

    def controleer(naam: str) -> None:
        fouten.extend(
            f"{naam} {v['id']}: {v['help']}"
            for v in Axe().run(page).response["violations"]
            if v["impact"] in ("serious", "critical")
        )
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), naam

    controleer("gegevens")
    page.goto(f"{live_server.url}/account/verwijderen/", wait_until="networkidle")
    page.fill("#id_wachtwoord", secrets.token_urlsafe(16))
    page.click("button[type=submit]")
    page.wait_for_selector(".melding--fout")
    controleer("verwijderen")
    page.fill("#id_wachtwoord", WACHTWOORD)
    page.click("button[type=submit]")
    page.wait_for_selector("text=Je account en al je gegevens zijn verwijderd.")
    controleer("verwijderd")
    assert fouten == [] and meldingen == []
    assert not Gebruiker.objects.filter(pk=student.pk).exists()


@pytest.mark.eis("SEC-HDR-02", "NFR-GBR-03", "FR-PAD-01", "FR-VRS-02", "FR-VRS-04")
def test_pad_station_en_versscherm_zonder_csp_meldingen_en_ernstige_fouten(page, live_server):
    meldingen: list[str] = []
    page.on("console", lambda m: meldingen.append(m.text) if m.type == "error" else None)
    fouten: list[str] = []
    student = maak()
    d1 = maak_vers("D1", 1, 1, "jaya hanumāna jñāna guna sāgara")
    maak_vers("D2", 2, 1)
    # Een opdracht en een reactie van de leraar: Mijn pad, Berichten en Reflecties tonen ze (#49).
    Opdracht.objects.create(
        student=student, vers=d1, toelichting="Zing dit vers.", streefdatum="2026-12-20"
    )
    reflectie = Reflectie.objects.create(
        gebruiker=student, vers=d1, tekst="Over de ring.", gedeeld=True
    )
    Reactie.objects.create(reflectie=reflectie, tekst="Mooi gezegd.")
    woord = Woord.objects.create(woord="Hanumāna", betekenis="met de kaak", verzen=["D1"])
    page.set_viewport_size({"width": 320, "height": 800})
    page.goto(f"{live_server.url}/inloggen/", wait_until="networkidle")
    page.fill("#id_email", "student@voorbeeld.test")
    page.fill("#id_wachtwoord", WACHTWOORD)
    page.click("button[type=submit]")
    page.wait_for_url("**/pad/")
    for adres in ("/pad/", "/pad/station/1/", "/berichten/", "/reflecties/", "/vers/D1/"):
        page.goto(f"{live_server.url}{adres}", wait_until="networkidle")
        fouten.extend(
            f"{adres} {v['id']}: {v['help']}"
            for v in Axe().run(page).response["violations"]
            if v["impact"] in ("serious", "critical")
        )
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), adres
    # Een chip wisselt met HTMX alleen het laagvak: geen nieuwe pagina, de focus blijft op de chip.
    page.evaluate("window.zelfdePagina = true")
    page.focus("#chip-woord")
    page.keyboard.press("Enter")
    page.wait_for_selector("#chip-woord[aria-current=true]")
    assert page.url.endswith("/vers/D1/laag/woord/")
    assert (
        page.evaluate("window.zelfdePagina === true && document.activeElement.id") == "chip-woord"
    )
    page.click(f"a[href='#woord-{woord.pk}']")
    assert page.evaluate("document.querySelector(':target').id") == f"woord-{woord.pk}"
    fouten.extend(
        f"woord {v['id']}: {v['help']}"
        for v in Axe().run(page).response["violations"]
        if v["impact"] in ("serious", "critical")
    )
    # E8 §6: de laag verschijnt in hooguit 200 ms, zonder beweging bij "verminderde beweging".
    duur = "getComputedStyle(document.querySelector('.laag')).animationDuration"
    assert page.evaluate(duur) == "0.2s"
    page.emulate_media(reduced_motion="reduce")
    assert page.evaluate(duur) == "0s"
    assert fouten == [] and meldingen == []


@pytest.mark.eis("SEC-HDR-02", "NFR-GBR-03", "FR-OEF-01", "FR-WRD-01", "FR-WRD-02")
def test_oefenen_woordenlijst_en_kaarten_zonder_csp_meldingen_en_ernstige_fouten(page, live_server):
    meldingen: list[str] = []
    page.on("console", lambda m: meldingen.append(m.text) if m.type == "error" else None)
    fouten: list[str] = []

    def axe(naam: str) -> None:
        fouten.extend(
            f"{naam} {v['id']}: {v['help']}"
            for v in Axe().run(page).response["violations"]
            if v["impact"] in ("serious", "critical")
        )
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), naam

    maak()
    Oefenvraag.objects.create(
        station=1, nummer=1, vraag="Wat poetst de *dichter*?", opties=["a", "b", "c"], juist=1
    )
    Woord.objects.create(woord="Śrī", devanagari="श्री", betekenis="eerbiedig, *heilig*")
    page.set_viewport_size({"width": 320, "height": 800})
    page.goto(f"{live_server.url}/inloggen/?next=/oefenen/station/1/", wait_until="networkidle")
    page.fill("#id_email", "student@voorbeeld.test")
    page.fill("#id_wachtwoord", WACHTWOORD)
    page.click("button[type=submit]")
    page.click("text=Begin met oefenen")
    page.wait_for_selector("fieldset")
    axe("vraag")
    page.click("text=Controleer je antwoord")  # zonder keuze: de browser houdt het tegen
    assert page.locator(".melding--fout").count() == 0
    page.check("input[value='0']")
    page.click("text=Controleer je antwoord")
    page.wait_for_selector("#uitleg-kop")
    axe("uitleg")
    page.click("text=Bekijk je score")
    page.wait_for_selector(".scores")
    axe("score")
    page.goto(f"{live_server.url}/woordenlijst/?q=sri", wait_until="networkidle")
    axe("woordenlijst")
    page.goto(f"{live_server.url}/woordenlijst/kaarten/", wait_until="networkidle")
    page.click("summary")
    assert page.locator("details p").is_visible()
    axe("kaarten")
    assert fouten == [] and meldingen == []


@pytest.mark.eis("SEC-HDR-02", "NFR-GBR-03", "FR-REF-01", "FR-FBK-01")
def test_reflecties_en_feedback_zonder_csp_meldingen_en_ernstige_fouten(page, live_server):
    meldingen: list[str] = []
    page.on("console", lambda m: meldingen.append(m.text) if m.type == "error" else None)
    fouten: list[str] = []

    def bekijk(adres: str) -> None:
        if adres:
            page.goto(f"{live_server.url}{adres}", wait_until="networkidle")
        # Midden in het verschijnen van de laag (200 ms) is het contrast nog te laag.
        page.evaluate("Promise.all(document.getAnimations().map(a => a.finished))")
        fouten.extend(
            f"{page.url} {v['id']}: {v['help']}"
            for v in Axe().run(page).response["violations"]
            if v["impact"] in ("serious", "critical")
        )
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), adres

    maak()
    maak_vers("D1", 1, 1)
    page.set_viewport_size({"width": 320, "height": 800})
    page.goto(f"{live_server.url}/inloggen/", wait_until="networkidle")
    page.fill("#id_email", "student@voorbeeld.test")
    page.fill("#id_wachtwoord", WACHTWOORD)
    page.click("button[type=submit]")
    page.wait_for_url("**/pad/")
    bekijk("/reflecties/")  # lege toestand
    bekijk("/vers/D1/laag/stilte/")
    page.fill("#id_tekst", "Een reflectie uit de browsertest.")
    page.click("text=Reflectie opslaan")
    page.wait_for_selector(".reflectie")
    bekijk("")
    bekijk("/reflecties/")
    bekijk("/feedback/?vers=D1")
    page.fill("#id_tekst", "Feedback uit de browsertest.")
    page.click("button[type=submit]")
    page.wait_for_selector(".melding--goed")
    bekijk("")
    assert fouten == [] and meldingen == []


@pytest.mark.eis("SEC-HDR-02", "NFR-GBR-03", "FR-REC-01", "FR-REC-02", "FR-REC-03")
def test_reciteerscherm_zonder_csp_meldingen_en_ernstige_fouten(page, live_server):
    meldingen: list[str] = []
    page.on("console", lambda m: meldingen.append(m.text) if m.type == "error" else None)
    maak()
    maak_vers("D1", 1, 1, "jaya hanumāna jñāna guna sāgara\njaya kapīsa tihũ loka ujāgara")
    maak_vers("SD", 43, 6)
    page.set_viewport_size({"width": 320, "height": 800})
    page.goto(f"{live_server.url}/inloggen/?next=/reciteren/", wait_until="networkidle")
    page.fill("#id_email", "student@voorbeeld.test")
    page.fill("#id_wachtwoord", WACHTWOORD)
    page.click("button[type=submit]")
    page.wait_for_url("**/reciteren/")
    page.fill("#id_aantal", "0")
    page.click("text=Opslaan")
    page.wait_for_selector(".melding--fout")
    page.fill("#id_aantal", "11")
    page.fill("#id_notitie", "Rustig, met een opname")
    page.click("text=Opslaan")
    page.wait_for_selector(".logboek li")
    fouten = [
        f"{v['id']}: {v['help']}"
        for v in Axe().run(page).response["violations"]
        if v["impact"] in ("serious", "critical")
    ]
    assert fouten == [] and meldingen == []
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


@pytest.mark.eis("SEC-HDR-02", "NFR-GBR-03", "FR-GDS-01", "FR-GDS-02", "FR-GDS-08", "FR-KEN-05")
def test_gids_toestemming_en_gesprek_zonder_csp_meldingen_en_ernstige_fouten(
    page, live_server, monkeypatch, settings
):
    settings.MISTRAL_API_KEY = secrets.token_urlsafe(24)
    nep = NepMistral()
    monkeypatch.setattr(httpx, "post", nep)  # nooit een echte aanroep naar Mistral
    meldingen: list[str] = []
    page.on("console", lambda m: meldingen.append(m.text) if m.type == "error" else None)
    fouten: list[str] = []

    def axe(naam: str) -> None:
        fouten.extend(
            f"{naam} {v['id']}: {v['help']}"
            for v in Axe().run(page).response["violations"]
            if v["impact"] in ("serious", "critical")
        )
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), naam

    maak()
    maak_vers("D1", 1, 1)
    page.set_viewport_size({"width": 320, "height": 800})
    page.goto(f"{live_server.url}/inloggen/?next=/vers/D1/gids/", wait_until="networkidle")
    page.fill("#id_email", "student@voorbeeld.test")
    page.fill("#id_wachtwoord", WACHTWOORD)
    page.click("button[type=submit]")
    page.wait_for_url("**/vers/D1/gids/")
    axe("toestemming")
    page.click("text=Ik geef toestemming")
    page.wait_for_selector("#id_vraag")
    axe("leeg gesprek")
    # Met HTMX: het antwoord verschijnt in het gesprek, zonder nieuwe pagina, en het veld is leeg.
    page.evaluate("window.zelfdePagina = true")
    page.fill("#id_vraag", "Wat betekent Hanuman?")
    page.click("text=Vraag stellen")
    page.wait_for_selector(".bericht--gids")
    assert page.evaluate("window.zelfdePagina === true")
    assert page.input_value("#id_vraag") == ""
    assert "Bronnen:" in page.inner_text(".bericht__bron")
    axe("gesprek")
    assert len(nep.chat) == 1
    assert fouten == [] and meldingen == []


@pytest.mark.eis(
    "SEC-HDR-02",
    "NFR-GBR-03",
    "FR-LER-01",
    "FR-LER-02",
    "FR-LER-03",
    "FR-LER-04",
    "FR-LER-05",
    "FR-KEN-07",
)
def test_leraarsschermen_zonder_csp_meldingen_en_ernstige_fouten(page, live_server):
    meldingen: list[str] = []
    # De lege notitie geeft bewust 400 (zoals een ongeldige reflectie); dat is geen CSP-melding.
    page.on(
        "console",
        lambda m: meldingen.append(m.text) if m.type == "error" and "400" not in m.text else None,
    )
    fouten: list[str] = []

    def bekijk(adres: str) -> None:
        if adres:
            page.goto(f"{live_server.url}{adres}", wait_until="networkidle")
        fouten.extend(
            f"{page.url} {v['id']}: {v['help']}"
            for v in Axe().run(page).response["violations"]
            if v["impact"] in ("serious", "critical")
        )
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), adres

    apparaat = beheerder_met_tweestap()
    student = maak()
    vers = maak_vers("D1", 1, 1)
    Voortgang.objects.create(gebruiker=student, vers=vers, soort="klank")
    Reflectie.objects.create(gebruiker=student, vers=vers, tekst="Gedeeld.", gedeeld=True)
    Feedback.objects.create(gebruiker=student, vers=vers, tekst="Graag langzamer.")
    Opdracht.objects.create(student=student, station=1, toelichting="Lees station 1.")
    Reactie.objects.create(reflectie=Reflectie.objects.get(gebruiker=student), tekst="Mooi.")
    Document.objects.create(
        pad="commentaar/ring.md",
        titel="De ring in de mond",
        bron="Samengevat",
        auteur_traditie="—",
        soort="commentaar",
        licentie="samenvatting",
        status="goedgekeurd",
        geimporteerd_op=timezone.now(),
    )
    detail = f"/leraar/student/{Gebruiker.objects.get(pk=student.pk).kenmerk}/"
    page.goto(f"{live_server.url}/inloggen/", wait_until="networkidle")
    log_in_met_code(page, apparaat)
    page.wait_for_url(f"{live_server.url}/pad/")
    for breedte in (320, 1280):
        page.set_viewport_size({"width": breedte, "height": 800})
        bekijk("/leraar/")
        bekijk(detail)
        bekijk("/leraar/feedback/")
        bekijk("/leraar/aanmeldingen/")
        bekijk("/leraar/kennis/")
    page.goto(f"{live_server.url}{detail}", wait_until="networkidle")
    page.click("text=Notitie opslaan")  # leeg: met foutmelding
    page.wait_for_selector(".melding--fout")
    bekijk("")
    assert fouten == [] and meldingen == []


@pytest.mark.eis("NFR-GBR-03")
def test_hele_pad_met_alleen_het_toetsenbord(page, live_server, monkeypatch, settings):
    """P17, handmatige toets: aanmelden, inloggen, reflectie en gids zonder muis. Elke focus is
    zichtbaar, het lokveld krijgt geen focus, en het antwoord van de gids staat in een gebied dat
    een schermlezer voorleest."""
    settings.MISTRAL_API_KEY = secrets.token_urlsafe(24)
    monkeypatch.setattr(httpx, "post", NepMistral())  # nooit een echte aanroep naar Mistral
    onzichtbaar: list[str] = []

    def tab_naar(selector: str) -> None:
        for _ in range(80):
            page.keyboard.press("Tab")
            stand = page.evaluate(
                """s => { const e = document.activeElement, c = getComputedStyle(e);
                return [e.matches(s), e.name === 'website',
                        c.outlineStyle !== 'none' || c.boxShadow !== 'none',
                        e.outerHTML.slice(0, 80)] }""",
                selector,
            )
            assert not stand[1], "het lokveld krijgt focus"
            if not stand[2]:
                onzichtbaar.append(stand[3])
            if stand[0]:
                return
        raise AssertionError(f"{selector} niet bereikt met Tab")

    def typ(selector: str, tekst: str) -> None:
        tab_naar(selector)
        page.keyboard.type(tekst)

    page.set_viewport_size({"width": 320, "height": 800})
    page.goto(f"{live_server.url}/aanmelden/", wait_until="networkidle")
    typ("#id_naam", "Sita")
    typ("#id_email", "sita@voorbeeld.test")
    typ("#id_wachtwoord", secrets.token_urlsafe(16))
    tab_naar("#id_herkomst")
    page.keyboard.press("ArrowDown")
    for vinkje in ("#id_leeftijd", "#id_toestemming"):
        tab_naar(vinkje)
        page.keyboard.press("Space")
    tab_naar("button[type=submit]")
    page.keyboard.press("Enter")
    page.wait_for_url("**/verstuurd/")
    assert Gebruiker.objects.filter(email="sita@voorbeeld.test").exists()

    maak()
    maak_vers("D1", 1, 1)
    page.goto(f"{live_server.url}/inloggen/?next=/vers/D1/laag/stilte/", wait_until="networkidle")
    typ("#id_email", "student@voorbeeld.test")
    typ("#id_wachtwoord", WACHTWOORD)
    page.keyboard.press("Enter")
    page.wait_for_url(f"{live_server.url}/vers/D1/laag/stilte/", wait_until="networkidle")
    typ("#id_tekst", "Een reflectie met alleen het toetsenbord.")
    tab_naar("button[type=submit]")
    page.keyboard.press("Enter")
    page.wait_for_selector(".reflectie")
    assert Reflectie.objects.filter(tekst__startswith="Een reflectie met alleen").exists()

    page.goto(f"{live_server.url}/vers/D1/gids/", wait_until="networkidle")
    tab_naar("form.kaart button[type=submit]")  # Ik geef toestemming
    page.keyboard.press("Enter")
    page.wait_for_selector("#id_vraag")
    typ("#id_vraag", "Wat betekent Hanuman?")
    tab_naar("#vraagformulier button[type=submit]")
    page.keyboard.press("Enter")
    page.wait_for_selector("[aria-live] .bericht--gids")
    assert onzichtbaar == []
