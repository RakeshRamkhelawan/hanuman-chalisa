"""Dashboard voor de beheerder (#171, FR-LER-13) en de knop naar de leraarsomgeving (FR-LER-14).
De fixture `leraar` is Loes, beheerder."""

from datetime import timedelta

import pytest
from django.utils import timezone

from accounts.models import Gebruiker
from accounts.tests.test_inloggen import maak
from begeleiding.tests.test_begeleiding import _leraar
from feedback.models import Feedback
from gids.models import Bericht, Gesprek
from kern.models import Backupronde, Beveiligingslog
from leerpad.models import VersAfgerond, Voortgang
from leerpad.tests.hulp import kort, maak_vers
from meldingen.models import Uitgaand
from reflecties.models import Reflectie

DASHBOARD = "/leraar/dashboard/"
GEHEIM = "Mijn twijfel over Hanuman"


def getal(html: str, label: str) -> str:
    return html.split(f'">{label}<', 1)[1].split('kerncijfer__getal">')[1].split("<")[0]


@pytest.mark.eis("FR-LER-13", "SEC-TOE-02")
def test_alleen_de_beheerder_ziet_het_dashboard(client, client_a, client_leraar):
    _rama, client_rama = _leraar("rama@voorbeeld.test", "Rama")
    for ander in (client, client_a, client_rama):
        assert ander.get(DASHBOARD).status_code == 404
    antwoord = client_leraar.get(DASHBOARD)
    assert antwoord.status_code == 200
    assert 'href="/leraar/dashboard/"' in kort(antwoord)  # eerste item in het zijmenu
    assert 'href="/leraar/dashboard/"' not in kort(client_rama.get("/leraar/"))


@pytest.mark.eis("FR-LER-13", "SEC-TOE-03")
def test_dashboard_telt_studenten_voortgang_wachtrij_en_site(client_leraar, leraar):
    nu = timezone.now()
    sita, kaikeyi = maak("sita@voorbeeld.test"), maak("kaikeyi@voorbeeld.test")
    maak("oud@voorbeeld.test")
    Gebruiker.objects.filter(email="oud@voorbeeld.test").update(
        laatst_actief=nu - timedelta(days=20), aangemaakt=nu - timedelta(days=40)
    )
    vers = maak_vers("V2", 1, 2)
    Voortgang.objects.create(gebruiker=sita, vers=vers, soort="klank")
    VersAfgerond.objects.create(gebruiker=sita, vers=vers)
    Feedback.objects.create(gebruiker=sita, tekst="Feedback")
    Reflectie.objects.create(gebruiker=sita, vers=vers, tekst=GEHEIM, gedeeld=True)
    gesprek = Gesprek.objects.create(gebruiker=kaikeyi, vers=vers)
    Bericht.objects.create(gesprek=gesprek, rol=Bericht.Rol.STUDENT, tekst=GEHEIM)
    Bericht.objects.create(
        gesprek=gesprek,
        rol=Bericht.Rol.GIDS,
        tekst="Antwoord",
        tokens_in=1_000_000,
        tokens_uit=1_000_000,
    )
    Uitgaand.objects.create(
        aan="x@voorbeeld.test", sjabloon="s", onderwerp="o", tekst="t", html="h", opgegeven_op=nu
    )
    Beveiligingslog.objects.create(gebeurtenis=Beveiligingslog.Soort.INLOGGEN_MISLUKT)
    Backupronde.objects.create(gelukt=True, grootte=982563)

    html = kort(client_leraar.get(DASHBOARD))
    assert getal(html, "Studenten") == "3"
    assert getal(html, "Actief deze week") == "2"
    assert getal(html, "Nieuw deze week") == "2"
    assert getal(html, "Staat twee weken stil") == "1"
    assert 'value="1"' in html.split("2. ")[1].split("</tr>")[0]  # Sita bij station 2
    assert "Deze maand is 1 vers afgerond." in html
    assert getal(html, "Nieuwe feedback") == "1"
    assert getal(html, "Reflecties zonder reactie") == "1"
    assert getal(html, "Vragen aan de gids deze maand") == "1"
    assert getal(html, "Kosten van de gids deze maand (schatting)") == "€ 0,62"
    assert getal(html, "Mails niet verstuurd (30 dagen)") == "1"
    assert getal(html, "Mislukte inlogpogingen (7 dagen)") == "1"
    assert "Laatste back-up gelukt" in html
    assert GEHEIM not in html


@pytest.mark.eis("FR-LER-13")
def test_mislukte_of_oude_back_up_geeft_een_waarschuwing(client_leraar):
    assert "Er is nog geen back-up vastgelegd." in kort(client_leraar.get(DASHBOARD))
    oud = Backupronde.objects.create(gelukt=True)
    Backupronde.objects.filter(pk=oud.pk).update(aangemaakt=timezone.now() - timedelta(days=2))
    assert "is mislukt of te oud" in kort(client_leraar.get(DASHBOARD))
    Backupronde.objects.create(gelukt=False)
    assert "is mislukt of te oud" in kort(client_leraar.get(DASHBOARD))


@pytest.mark.eis("FR-LER-14")
def test_leraar_ziet_in_de_navigatie_een_knop_naar_de_leraarsomgeving(client_a, client_leraar):
    _rama, client_rama = _leraar("rama@voorbeeld.test", "Rama")
    assert 'href="/leraar/"' in kort(client_rama.get("/pad/"))
    assert 'href="/leraar/dashboard/"' in kort(client_leraar.get("/pad/"))
    assert 'href="/leraar/' not in kort(client_a.get("/pad/"))
