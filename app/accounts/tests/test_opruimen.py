"""Opruimen van oude links, sessies en beveiligingslog (E7, SEC-AUT-06, SEC-SES-05, SEC-LOG-03,
#112, #30)."""

import secrets
from datetime import timedelta

import pytest
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.core.cache import cache
from django.core.management import call_command
from django.db import connection
from django.utils import timezone

from accounts.models import Gebruiker, Token
from kern.models import Beveiligingslog

pytestmark = pytest.mark.django_db


def sessie(over: timedelta) -> str:
    store = SessionStore()
    store["iets"] = 1
    store.create()
    Session.objects.filter(session_key=store.session_key).update(expire_date=timezone.now() + over)
    return store.session_key


def link(gebruiker: Gebruiker, **velden: object) -> str:
    ruw = Token.maak(gebruiker, Token.Soort.HERSTELLEN, timedelta(hours=1))
    Token.objects.filter(token_hash=Token.geldig(ruw, "herstellen").token_hash).update(**velden)
    return ruw


@pytest.mark.eis("SEC-AUT-06", "SEC-SES-05")
def test_gebruikte_en_verlopen_links_en_sessies_verdwijnen_geldige_blijven():
    sita = Gebruiker.objects.create_user(
        email="sita@voorbeeld.test",
        wachtwoord=secrets.token_urlsafe(16),
        naam="Sita",
        herkomst="anders",
        leeftijd_bevestigd=True,
        toestemming_op=timezone.now(),
        toestemming_versie="test",
    )
    geldig = link(sita)
    link(sita, verloopt_op=timezone.now() - timedelta(seconds=1))
    link(sita, gebruikt_op=timezone.now())
    blijft = sessie(timedelta(days=1))
    sessie(-timedelta(seconds=1))

    cache.set("verlopen", 1)
    cache.set("geldig", 1)
    with connection.cursor() as cursor:  # de databasecache ruimt verlopen regels zelf niet op
        cursor.execute(
            "UPDATE cache SET expires = %s WHERE cache_key LIKE %s",
            [timezone.now() - timedelta(seconds=1), "%verlopen"],
        )

    call_command("ruim_tokens_op")

    assert Token.objects.count() == 1 and Token.geldig(geldig, "herstellen")
    assert list(Session.objects.values_list("session_key", flat=True)) == [blijft]
    assert cache.get("geldig") == 1
    with connection.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM cache WHERE cache_key LIKE %s", ["%verlopen"])
        assert cursor.fetchone()[0] == 0


@pytest.mark.eis("SEC-LOG-03")
def test_beveiligingslog_ouder_dan_90_dagen_verdwijnt():
    oud, recent = (
        Beveiligingslog.objects.create(gebeurtenis=Beveiligingslog.Soort.INLOGGEN_MISLUKT)
        for _ in range(2)
    )
    Beveiligingslog.objects.filter(pk=oud.pk).update(
        aangemaakt=timezone.now() - timedelta(days=90, minutes=1)
    )
    Beveiligingslog.objects.filter(pk=recent.pk).update(
        aangemaakt=timezone.now() - timedelta(days=89)
    )

    call_command("ruim_tokens_op")

    assert list(Beveiligingslog.objects.values_list("pk", flat=True)) == [recent.pk]
