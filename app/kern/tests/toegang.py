"""Fixtures voor toegangstests in alle apps (SEC-TOE-05): student A tegen student B, en student
tegen leraar. Geladen via `pytest_plugins` in de conftest.py in de hoofdmap."""

import pytest
from django.test import Client

from accounts.tests.test_inloggen import inloggen, maak

A = "student-a@voorbeeld.test"
B = "student-b@voorbeeld.test"
LERAAR = "leraar@voorbeeld.test"


def _ingelogd(email: str) -> Client:
    client = Client()
    assert inloggen(client, email).status_code == 302
    return client


@pytest.fixture
def student_a(db):
    return maak(A)


@pytest.fixture
def student_b(db):
    return maak(B)


@pytest.fixture
def leraar(db):
    return maak(LERAAR, rol="beheerder")  # Loes (ADR 0035); een gewone leraar: zie begeleiding


@pytest.fixture
def client_a(student_a):
    return _ingelogd(A)


@pytest.fixture
def client_b(student_b):
    return _ingelogd(B)


@pytest.fixture
def client_leraar(leraar):
    return _ingelogd(LERAAR)
