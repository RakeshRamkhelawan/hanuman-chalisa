"""Fixtures voor toegangstests in alle apps (SEC-TOE-05): student A tegen student B, en student
tegen leraar. Geladen via `pytest_plugins` in de conftest.py in de hoofdmap."""

import pytest
from django.test import Client
from django_otp.plugins.otp_totp.models import TOTPDevice

from accounts.tests.test_inloggen import inloggen, maak
from accounts.tests.test_tweestap import code

A = "student-a@voorbeeld.test"
B = "student-b@voorbeeld.test"
LERAAR = "leraar@voorbeeld.test"


def _ingelogd(email: str) -> Client:
    client = Client()
    assert inloggen(client, email).status_code == 302
    if apparaat := TOTPDevice.objects.filter(user__email=email).first():
        assert client.post("/inloggen/code/", {"code": code(apparaat)}).status_code == 302
    return client


@pytest.fixture
def student_a(db):
    return maak(A)


@pytest.fixture
def student_b(db):
    return maak(B)


@pytest.fixture
def leraar(db):
    leraar = maak(LERAAR, rol="beheerder")  # Loes (ADR 0035); een gewone leraar: zie begeleiding
    TOTPDevice.objects.create(user=leraar, name="telefoon", confirmed=True)  # verplicht (#55)
    return leraar


@pytest.fixture
def client_a(student_a):
    return _ingelogd(A)


@pytest.fixture
def client_b(student_b):
    return _ingelogd(B)


@pytest.fixture
def client_leraar(leraar):
    return _ingelogd(LERAAR)
