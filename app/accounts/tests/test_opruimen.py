"""Opruimen van oude links en sessies (E7, SEC-AUT-06, SEC-SES-05, #112)."""

import secrets
from datetime import timedelta

import pytest
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.utils import timezone

from accounts.models import Gebruiker, Token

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

    call_command("ruim_tokens_op")

    assert Token.objects.count() == 1 and Token.geldig(geldig, "herstellen")
    assert list(Session.objects.values_list("session_key", flat=True)) == [blijft]
