import secrets
from datetime import timedelta

import pytest
from django import forms
from django.contrib.auth import authenticate
from django.core.exceptions import FieldError
from django.core.management import CommandError, call_command
from django.db import IntegrityError
from django.urls import URLPattern, get_resolver
from django.utils import timezone

from accounts.models import Gebruiker, Token

pytestmark = pytest.mark.django_db

WACHTWOORD = secrets.token_urlsafe(16)  # per testrun anders; nooit een vaste waarde


def maak(email: str = "Student@Example.test", **velden) -> Gebruiker:
    standaard = {
        "naam": "Test Student",
        "herkomst": Gebruiker.Herkomst.TEMPEL,
        "leeftijd_bevestigd": True,
        "toestemming_op": timezone.now(),
        "toestemming_versie": "2026-12",
    }
    return Gebruiker.objects.create_user(email, WACHTWOORD, **(standaard | velden))


@pytest.mark.eis("FR-ACC-10")
def test_geen_formulier_kan_de_rol_tonen_of_opslaan():
    class Alles(forms.ModelForm):
        class Meta:
            model = Gebruiker
            fields = "__all__"  # noqa: DJ007 (juist het ruimste formulier proberen)

    assert "rol" not in Alles.base_fields
    with pytest.raises(FieldError):

        class MetRol(forms.ModelForm):  # pylint: disable=unused-variable
            class Meta:
                model = Gebruiker
                fields = ["naam", "rol"]


@pytest.mark.eis("FR-ACC-10")
def test_geen_verzoek_kan_de_rol_wijzigen(client):
    gebruiker = maak()
    vaste_adressen = [
        "/" + str(p.pattern)
        for p in get_resolver().url_patterns
        if isinstance(p, URLPattern) and "<" not in str(p.pattern)
    ]
    assert vaste_adressen
    for adres in vaste_adressen:
        for methode in (client.post, client.put, client.patch):
            methode(adres, {"rol": "leraar", "email": gebruiker.email})
    gebruiker.refresh_from_db()
    assert gebruiker.rol == Gebruiker.Rol.STUDENT


@pytest.mark.eis("FR-ACC-10")
def test_alleen_het_beheercommando_zet_de_rol(capsys):
    gebruiker = maak()
    call_command("zet_rol", "STUDENT@example.test", "leraar")
    gebruiker.refresh_from_db()
    assert gebruiker.rol == Gebruiker.Rol.LERAAR
    with pytest.raises(CommandError):
        call_command("zet_rol", "onbekend@example.test", "leraar")
    with pytest.raises(CommandError):
        call_command("zet_rol", gebruiker.email, "directeur")
    call_command("zet_rol", gebruiker.email, "beheerder")  # ADR 0035
    gebruiker.refresh_from_db()
    assert gebruiker.rol == Gebruiker.Rol.BEHEERDER


@pytest.mark.eis("SEC-AUT-02")
def test_wachtwoord_met_argon2id():
    gebruiker = maak()
    soort, variant, _versie, instelling = gebruiker.password.split("$")[:4]
    assert (soort, variant, instelling) == ("argon2", "argon2id", "m=19456,t=2,p=1")
    assert gebruiker.check_password(WACHTWOORD)
    assert WACHTWOORD not in gebruiker.password


def test_email_in_kleine_letters_en_inloggen_ongeacht_hoofdletters():
    gebruiker = maak()
    assert gebruiker.email == "student@example.test"
    assert authenticate(username="STUDENT@EXAMPLE.TEST", password=WACHTWOORD) == gebruiker


def test_geblokkeerd_account_kan_niet_inloggen():
    maak(geblokkeerd=True)
    assert authenticate(username="student@example.test", password=WACHTWOORD) is None


def test_database_weigert_account_zonder_leeftijdsbevestiging():
    with pytest.raises(IntegrityError):
        maak(leeftijd_bevestigd=False)


@pytest.mark.eis("SEC-AUT-06")
def test_token_alleen_als_hash_en_eenmalig_binnen_geldigheid():
    gebruiker = maak()
    ruw = Token.maak(gebruiker, Token.Soort.BEVESTIGEN, timedelta(hours=24))
    token = Token.objects.get()
    assert ruw not in token.token_hash and len(token.token_hash) == 64
    assert Token.geldig(ruw, Token.Soort.BEVESTIGEN) == token
    assert Token.geldig(ruw, Token.Soort.HERSTELLEN) is None
    assert Token.geldig("verzonnen", Token.Soort.BEVESTIGEN) is None
    token.gebruikt_op = timezone.now()
    token.save()
    assert Token.geldig(ruw, Token.Soort.BEVESTIGEN) is None
    verlopen = Token.maak(gebruiker, Token.Soort.HERSTELLEN, timedelta(seconds=-1))
    assert Token.geldig(verlopen, Token.Soort.HERSTELLEN) is None
