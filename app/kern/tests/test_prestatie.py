"""Vraagteller en paginagewicht op de echte leerinhoud (NFR-PRF-05, NFR-PRF-06).

Met veel studenten, voortgang en reflecties: een vraag per rij (N+1) valt dan op.
"""

import re
import time
from io import StringIO
from pathlib import Path

import pytest
from django.contrib.staticfiles import finders
from django.core.management import call_command
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from django_otp.plugins.otp_totp.models import TOTPDevice

from accounts.models import Gebruiker
from accounts.tests.test_inloggen import maak
from begeleiding.models import Notitie, Opdracht
from feedback.models import Feedback
from inhoud.models import SOORTEN, Vers
from leerpad.models import Voortgang
from reflecties.models import Reflectie

MAX_VRAGEN = 15
# Bewust afwijkend: Mijn gegevens toont alles wat de app over je bewaart (AVG), met één vraag per
# soort gegevens en geen lus. Een nieuw soort gegevens telt één op; een lus valt er nog steeds uit.
UITZONDERING = {"/account/gegevens/": 22}
MAX_GEWICHT = 500_000  # bytes, onbewerkt; gzip maakt het op de server kleiner
STATISCH = re.compile(r"""(?:href|src)="/static/([^"?#]+)""")
# In de test loopt alles binnen een transactie; daar wordt transaction.atomic een savepoint.
# Op de server is dat BEGIN/COMMIT op de verbinding, geen databasevraag. Die tellen dus niet mee.
ECHT_GEEN_VRAAG = re.compile(r"(SAVEPOINT|RELEASE SAVEPOINT|ROLLBACK TO SAVEPOINT) ")
IN_CSS = re.compile(r"""url\(["']?([^"')?#]+)""")

OPENBAAR = ["/", "/privacy/", "/voorwaarden/", "/toegankelijkheid/", "/inloggen/", "/aanmelden/"]
STUDENT = [
    "/pad/",
    "/pad/station/1/",
    "/vers/1/",
    f"/vers/1/laag/{SOORTEN[0]}/",
    "/oefenen/station/1/",
    "/woordenlijst/",
    "/woordenlijst/kaarten/",
    "/reciteren/",
    "/reflecties/",
    "/vers/1/gids/",
    "/berichten/",
    "/feedback/",
    "/account/",
    "/account/gegevens/",
]
LERAAR = ["/leraar/", "/leraar/feedback/", "/leraar/aanmeldingen/", "/leraar/kennis/"]


@pytest.fixture
def gevuld(db):
    """De echte inhoud uit de skill, twintig studenten met voortgang en een leraar met tweestap."""
    call_command("importeer_inhoud", stdout=StringIO())
    verzen = list(Vers.objects.order_by("volgorde")[:20])
    studenten = [maak(f"student{i}@voorbeeld.test") for i in range(20)]
    leraar = Gebruiker.objects.get(
        pk=maak("leraar@voorbeeld.test", rol="leraar").pk
    )  # rol uit de db
    TOTPDevice.objects.create(user=leraar, name="app", confirmed=True)
    for student in studenten:
        for vers in verzen:
            Voortgang.objects.create(gebruiker=student, vers=vers, soort=SOORTEN[0])
        for vers in verzen[:5]:
            Reflectie.objects.create(gebruiker=student, vers=vers, tekst="Gedeeld.", gedeeld=True)
        Feedback.objects.create(gebruiker=student, vers=verzen[0], tekst="Graag langzamer.")
        Opdracht.objects.create(student=student, station=1, toelichting="Lees station 1.")
        Notitie.objects.create(student=student, schrijver=leraar, tekst="Zakelijke notitie.")
    student = Gebruiker.objects.get(pk=studenten[0].pk)
    Gebruiker.objects.filter(pk__in=[s.pk for s in studenten]).update(
        last_login=timezone.now(), gids_toestemming_op=timezone.now(), begeleider=leraar
    )
    return student, leraar


def _client(gebruiker: Gebruiker | None) -> Client:
    client = Client()
    if gebruiker:
        client.force_login(gebruiker)
        sessie = client.session  # zoals na echt inloggen (accounts.views._log_in)
        sessie.update({"ingelogd": time.time(), "actief": time.time(), "blijven": True})
        sessie.save()
    return client


def _adressen(gevuld) -> list[tuple[Gebruiker | None, str]]:
    student, leraar = gevuld
    detail = f"/leraar/student/{student.kenmerk}/"
    adressen: list[tuple[Gebruiker | None, str]] = [(None, a) for a in OPENBAAR]
    adressen += [(student, a) for a in STUDENT]
    adressen += [(leraar, a) for a in [*LERAAR, detail]]
    return adressen


@pytest.mark.eis("NFR-PRF-06")
def test_hoogstens_vijftien_databasevragen_per_pagina(gevuld):
    te_veel = []
    for gebruiker, adres in _adressen(gevuld):
        client = _client(gebruiker)
        client.get(adres)  # eerste keer vult de cache; de meting is een gewoon bezoek
        with CaptureQueriesContext(connection) as vragen:
            antwoord = client.get(adres)
        assert antwoord.status_code == 200, adres
        aantal = sum(not ECHT_GEEN_VRAAG.match(v["sql"]) for v in vragen.captured_queries)
        if aantal > UITZONDERING.get(adres, MAX_VRAGEN):
            te_veel.append(f"{adres}: {aantal}")
    assert not te_veel, te_veel


def _bestandsgrootte(pad: str, gezien: set[str]) -> int:
    if pad in gezien:
        return 0
    gezien.add(pad)
    gevonden = finders.find(pad)
    assert gevonden, pad
    bestand = Path(gevonden)
    grootte = bestand.stat().st_size
    if bestand.suffix == ".css":  # lettertypen en plaatjes uit de stijl tellen mee
        map_ = Path(pad).parent
        for verwijzing in IN_CSS.findall(bestand.read_text(encoding="utf-8")):
            if not verwijzing.startswith("data:"):
                grootte += _bestandsgrootte((map_ / verwijzing).as_posix(), gezien)
    return grootte


@pytest.mark.eis("NFR-PRF-05")
def test_paginagewicht_bij_eerste_bezoek_onder_500_kb(gevuld):
    for gebruiker, adres in _adressen(gevuld):
        html = _client(gebruiker).get(adres).content
        gezien: set[str] = set()
        totaal = len(html) + sum(
            _bestandsgrootte(p, gezien) for p in STATISCH.findall(html.decode())
        )
        assert totaal <= MAX_GEWICHT, f"{adres}: {totaal} bytes"
