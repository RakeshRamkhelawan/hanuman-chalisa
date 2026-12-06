"""Het beheerscherm op BEHEER_PAD (SEC-TOE-04, FR-INH-02)."""

import shutil
import time

import pytest

from accounts.tests.conftest import Klok
from accounts.tests.test_inloggen import FOUT, WACHTWOORD, inloggen, maak
from inhoud.models import Oefenvraag, Vers, Woord
from inhoud.skill import SKILL
from inhoud.tests.test_export import opdracht

pytestmark = pytest.mark.django_db
LERAAR = "loes@voorbeeld.test"


@pytest.fixture
def leraar(client):
    maak(LERAAR, rol="leraar")
    inloggen(client, LERAAR)
    return client


def bevestig(client, pad: str, wachtwoord: str = WACHTWOORD):
    return client.post(f"{pad}bevestigen/", {"wachtwoord": wachtwoord, "next": pad})


@pytest.mark.eis("SEC-TOE-04")
def test_geen_beheerscherm_op_admin_en_zonder_beheer_pad(leraar):
    assert leraar.get("/admin/").status_code == 404
    assert leraar.get("/beheer/").status_code == 404


@pytest.mark.eis("SEC-TOE-04")
def test_beheer_pad_bestaat_niet_voor_anoniem_en_student(client, beheer_pad):
    for adres in ("", "login/", "bevestigen/", "inhoud/vers/"):
        assert client.get(f"{beheer_pad}{adres}").status_code == 404, adres
    assert client.get("/admin/").status_code == 404
    maak()
    inloggen(client)
    for adres in ("", "bevestigen/", "inhoud/woord/"):
        assert client.get(f"{beheer_pad}{adres}").status_code == 404, adres
    assert bevestig(client, beheer_pad).status_code == 404


@pytest.mark.eis("SEC-TOE-04")
def test_leraar_komt_erin_na_bevestiging_van_het_wachtwoord(leraar, beheer_pad):
    antwoord = leraar.get(beheer_pad)
    assert antwoord.status_code == 302
    assert antwoord["Location"].startswith(f"{beheer_pad}bevestigen/?next=")
    assert "Bevestig je wachtwoord" in leraar.get(antwoord["Location"]).content.decode()
    assert bevestig(leraar, beheer_pad)["Location"] == beheer_pad
    assert "Beheer hanumanchalisa.nl" in leraar.get(beheer_pad).content.decode()
    # Inloggen gaat via de eigen inlogpagina, niet via die van Django-admin.
    assert leraar.get(f"{beheer_pad}login/").status_code == 404


@pytest.mark.eis("SEC-TOE-04")
def test_fout_wachtwoord_bij_bevestigen(leraar, beheer_pad):
    antwoord = bevestig(leraar, beheer_pad, FOUT)
    assert antwoord.status_code == 200
    assert "Dit wachtwoord klopt niet." in antwoord.content.decode()
    assert leraar.get(beheer_pad).status_code == 302


@pytest.mark.eis("SEC-TOE-04", "SEC-AUT-11")
def test_foute_bevestigingen_remmen_af_zoals_foute_inlogpogingen(leraar, beheer_pad):
    for _ in range(3):
        bevestig(leraar, beheer_pad, FOUT)
    antwoord = bevestig(leraar, beheer_pad)
    assert antwoord.status_code == 429
    assert leraar.get(beheer_pad).status_code == 302


@pytest.mark.eis("SEC-TOE-04")
def test_na_30_minuten_opnieuw_bevestigen(client, beheer_pad, monkeypatch):
    klok = Klok()
    monkeypatch.setattr(time, "time", klok)
    maak(LERAAR, rol="leraar")
    inloggen(client, LERAAR)
    bevestig(client, beheer_pad)
    klok.verder(20 * 60)
    assert client.get(beheer_pad).status_code == 200
    klok.verder(11 * 60)  # 31 minuten na de bevestiging; bezig blijven verlengt die niet
    antwoord = client.get(f"{beheer_pad}inhoud/woord/")
    assert antwoord.status_code == 302
    assert antwoord["Location"].startswith(f"{beheer_pad}bevestigen/")
    assert bevestig(client, beheer_pad).status_code == 302
    assert client.get(f"{beheer_pad}inhoud/woord/").status_code == 200


@pytest.mark.eis("FR-INH-02", "SEC-TOE-04")
def test_vers_woord_en_oefenvraag_bewerken_in_het_beheerscherm(leraar, beheer_pad):
    vers = Vers.objects.create(
        code="1", volgorde=3, station=1, devanagari="श्री", transliteratie="śrī", vertaling="eer"
    )
    woord = Woord.objects.create(woord="guru", betekenis="leraar")
    vraag = Oefenvraag.objects.create(
        station=1, nummer=1, vraag="Wie?", opties=["a", "b", "c"], juist=0
    )
    bevestig(leraar, beheer_pad)
    for adres in (
        "inhoud/vers/",
        f"inhoud/vers/{vers.pk}/change/",
        "inhoud/woord/",
        "inhoud/woord/add/",
        "inhoud/oefenvraag/",
        f"inhoud/oefenvraag/{vraag.pk}/change/",
    ):
        assert leraar.get(f"{beheer_pad}{adres}").status_code == 200, adres

    antwoord = leraar.post(
        f"{beheer_pad}inhoud/woord/{woord.pk}/change/",
        {"woord": "guru", "betekenis": "wie het donker verdrijft", "verzen": "[]"},
    )
    assert antwoord.status_code == 302
    woord.refresh_from_db()
    assert woord.betekenis == "wie het donker verdrijft"


@pytest.mark.eis("FR-INH-02", "FR-INH-03")
def test_vers_en_laag_bewerkt_in_het_beheerscherm_gaan_mee_in_de_export(
    leraar, beheer_pad, tmp_path
):
    """Het testscenario van Loes zonder de verspagina (#37): een vertaling en een laag aanpassen
    via het formulier zelf, opslaan, en de export schrijft het terug naar de skill."""
    kopie = shutil.copytree(SKILL, tmp_path / "skill")
    opdracht("importeer_inhoud", "--map", str(kopie))
    vers = Vers.objects.get(code="1")
    lagen = list(vers.lagen.order_by("id"))
    gegevens = {
        "devanagari": vers.devanagari,
        "transliteratie": vers.transliteratie,
        "vertaling": "Een vertaling uit het beheerscherm.",
        "lagen-TOTAL_FORMS": len(lagen),
        "lagen-INITIAL_FORMS": len(lagen),
        "lagen-MIN_NUM_FORMS": 0,
        "lagen-MAX_NUM_FORMS": 1000,
    }
    for n, laag in enumerate(lagen):
        tekst = "Een verhaal uit het beheerscherm." if laag.soort == "verhaal" else laag.tekst
        gegevens |= {
            f"lagen-{n}-id": laag.pk,
            f"lagen-{n}-vers": vers.pk,
            f"lagen-{n}-tekst": tekst,
            f"lagen-{n}-bronnen": laag.bronnen,
        }
    bevestig(leraar, beheer_pad)
    antwoord = leraar.post(f"{beheer_pad}inhoud/vers/{vers.pk}/change/", gegevens)
    assert antwoord.status_code == 302, antwoord.content.decode()[:2000]
    vers.refresh_from_db()
    assert vers.vertaling == "Een vertaling uit het beheerscherm."
    assert vers.lagen.get(soort="verhaal").tekst == "Een verhaal uit het beheerscherm."

    assert "Geen verschil" not in opdracht("exporteer_inhoud", "--map", str(kopie))
    tekst = "\n".join(p.read_text(encoding="utf-8") for p in kopie.rglob("*.md"))
    assert "Een vertaling uit het beheerscherm." in tekst
    assert "Een verhaal uit het beheerscherm." in tekst


@pytest.mark.eis("SEC-TOE-04")
def test_uitloggen_vanuit_het_beheerscherm(leraar, beheer_pad):
    bevestig(leraar, beheer_pad)
    assert leraar.post(f"{beheer_pad}logout/")["Location"] == "/inloggen/?uitgelogd"
    assert leraar.get(beheer_pad).status_code == 404
