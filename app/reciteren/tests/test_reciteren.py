"""Reciteren: de hele Chalisa, het logboek en het leerschema (FR-REC-01 t/m 03)."""

import re
from datetime import date, timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.test import Client
from django.utils import timezone
from django.utils.html import escape

from inhoud.models import Vers
from inhoud.skill import SKILL
from leerpad.tests.hulp import kort
from reciteren.models import Logregel
from reciteren.views import TIPS, WEKEN, huidige_week

pytestmark = pytest.mark.django_db


def regel(**velden) -> dict:
    return {"datum": timezone.localdate().isoformat(), "aantal": 3, "notitie": "", **velden}


@pytest.mark.eis("FR-REC-01")
def test_alle_43_verzen_in_volgorde_met_transliteratie(client_a):
    call_command("importeer_inhoud", stdout=StringIO())
    html = kort(client_a.get("/reciteren/"))
    verzen = list(Vers.objects.order_by("volgorde"))
    assert len(verzen) == 43
    assert re.findall(r"<h3>(.*?)</h3>", html) == [vers.naam for vers in verzen]
    plekken = [html.index(escape(" ".join(vers.transliteratie.split()))) for vers in verzen]
    assert plekken == sorted(plekken)
    assert html.count('lang="hi"') == 43
    assert 'href="/reciteren/" aria-current="page"' in html


@pytest.mark.eis("FR-REC-02")
def test_logregel_wordt_bewaard_en_getoond_met_totaal(client_a, student_a):
    html = kort(client_a.get("/reciteren/"))
    assert f'value="{timezone.localdate().isoformat()}"' in html  # standaard vandaag
    assert "Nog niets in je logboek." in html
    antwoord = client_a.post("/reciteren/", regel(datum="2026-11-03", aantal=11, notitie="Rustig"))
    assert antwoord["Location"] == "/reciteren/?opgeslagen#logboek"
    client_a.post("/reciteren/", regel(datum="2026-11-04", aantal=108))
    assert list(student_a.logregels.values_list("datum", "aantal", "notitie")) == [
        (date(2026, 11, 4), 108, ""),
        (date(2026, 11, 3), 11, "Rustig"),
    ]
    html = kort(client_a.get("/reciteren/?opgeslagen"))
    assert "Opgeslagen in je logboek." in html
    assert "Samen 119 keer gereciteerd." in html
    assert html.index("4 november 2026") < html.index("3 november 2026") < html.index("Rustig")


@pytest.mark.eis("FR-REC-02")
@pytest.mark.parametrize(
    ("velden", "fout"),
    [
        ({"aantal": 0}, "Zorg ervoor dat deze waarde minstens 1 is."),
        ({"aantal": 1009}, "Zorg ervoor dat deze waarde hoogstens 1008 is."),
        ({"notitie": "x" * 501}, "niet meer dan 500 tekens bevat (het zijn er nu 501)"),
        ({"datum": (date.today() + timedelta(days=2)).isoformat()}, "in de toekomst kan niet"),
        ({"datum": ""}, "Dit veld is verplicht."),
    ],
)
def test_grenzen_van_het_logboek(client_a, velden, fout):
    antwoord = client_a.post("/reciteren/", regel(**velden))
    assert antwoord.status_code == 200
    assert fout in kort(antwoord)
    assert not Logregel.objects.exists()


@pytest.mark.eis("FR-REC-02")
def test_grenswaarden_mogen_wel(client_a):
    client_a.post("/reciteren/", regel(aantal=1, notitie="x" * 500))
    client_a.post("/reciteren/", regel(aantal=1008))
    assert sorted(Logregel.objects.values_list("aantal", flat=True)) == [1, 1008]


@pytest.mark.eis("FR-REC-02", "SEC-TOE-02")
def test_logboek_van_a_is_niet_zichtbaar_of_te_verwijderen_voor_b(client_a, client_b):
    client_a.post("/reciteren/", regel(aantal=7, notitie="Alleen voor A"))
    van_a = Logregel.objects.get()
    html = kort(client_b.get("/reciteren/"))
    assert "Alleen voor A" not in html and "Nog niets in je logboek." in html
    assert client_b.post("/reciteren/", {"verwijder": van_a.pk}).status_code == 404
    assert client_b.post("/reciteren/", {"verwijder": "x"}).status_code == 404
    assert client_b.post("/reciteren/", {"verwijder": "²"}).status_code == 404  # geen 500
    assert Logregel.objects.filter(pk=van_a.pk).exists()
    antwoord = client_a.post("/reciteren/", {"verwijder": van_a.pk})
    assert antwoord["Location"] == "/reciteren/?verwijderd#logboek"
    assert not Logregel.objects.exists()


@pytest.mark.eis("FR-REC-03")
@pytest.mark.parametrize(
    ("dagen", "week"), [(None, 1), (0, 1), (6, 1), (7, 2), (13, 2), (14, 3), (27, 4), (400, 4)]
)
def test_huidige_week_telt_vanaf_de_eerste_logregel(dagen, week):
    vandaag = date(2026, 12, 6)
    begin = None if dagen is None else vandaag - timedelta(days=dagen)
    assert huidige_week(begin, vandaag) == week


@pytest.mark.eis("FR-REC-03")
def test_scherm_markeert_de_huidige_week(client_a, student_a):
    assert 'class="weken__huidig" aria-current="step"> <span> <strong>Week 1' in kort(
        client_a.get("/reciteren/")
    )
    vandaag = timezone.localdate()
    for dagen in (8, 1):  # de oudste logregel telt, niet de nieuwste
        Logregel.objects.create(gebruiker=student_a, datum=vandaag - timedelta(dagen), aantal=1)
    html = kort(client_a.get("/reciteren/"))
    assert html.count('aria-current="step"') == 1
    assert 'aria-current="step"> <span> <strong>Week 2</strong>' in html


@pytest.mark.eis("FR-REC-03")
def test_leerschema_is_dat_uit_de_skill():
    tekst = (SKILL / "references" / "recitatie.md").read_text(encoding="utf-8")
    deel = tekst.split("## Leerschema", 1)[1].split("\n", 1)[1].split("\n## ", 1)[0]
    verwacht = [
        f"{n}. **Week {n}:** {blok} ({thema}). {tip}".strip()
        for n, (blok, thema, tip) in enumerate(WEKEN, start=1)
    ] + [f"- {tip}" for tip in TIPS]
    assert " ".join(deel.split()) == " ".join(verwacht)


def test_alleen_ingelogd(client):
    assert client.get("/reciteren/")["Location"] == "/inloggen/?next=/reciteren/"
    assert client.post("/reciteren/", regel()).status_code == 302
    assert not Logregel.objects.exists()


def test_opslaan_vraagt_een_csrf_token(student_a):
    client = Client(enforce_csrf_checks=True)
    client.force_login(student_a)
    assert client.post("/reciteren/", regel()).status_code == 403
    assert not Logregel.objects.exists()
