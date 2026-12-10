"""Hulp voor de gebruiksscenario's in de browser (#164): inloggen en meldingen van de browser."""

import re

import pytest
from django.core.cache import cache
from django_otp.plugins.otp_totp.models import TOTPDevice

from accounts.tests.test_inloggen import WACHTWOORD
from accounts.tests.test_tweestap import code
from meldingen.models import Uitgaand


@pytest.fixture(autouse=True)
def schone_limieten():
    """Elk scenario begint zonder afremming van eerdere inlogpogingen op 127.0.0.1."""
    cache.clear()


@pytest.fixture
def browserfouten(page) -> list[str]:
    """Foutmeldingen in de console (CSP, JavaScript); elk scenario eindigt met een lege lijst."""
    fouten: list[str] = []
    page.on("console", lambda m: fouten.append(m.text) if m.type == "error" else None)
    return fouten


def log_in(page, basis: str, email: str, wachtwoord: str = WACHTWOORD, naar: str = "") -> None:
    page.goto(f"{basis}/inloggen/{'?next=' + naar if naar else ''}", wait_until="networkidle")
    page.fill("#id_email", email)
    page.fill("#id_wachtwoord", wachtwoord)
    page.click("button[type=submit]")


def log_in_met_code(page, basis: str, apparaat: TOTPDevice) -> None:
    log_in(page, basis, apparaat.user.email)
    page.wait_for_selector("#id_code")
    page.fill("#id_code", code(apparaat))
    page.click("button[type=submit]")


def link_uit_laatste_mail(sjabloon: str) -> str:
    """Het pad van de link in de laatste mail van deze soort (de host is die van de testserver)."""
    mail = Uitgaand.objects.filter(sjabloon=sjabloon).latest("pk")
    return re.search(r"https?://[^/\s]+(/\S+)", mail.tekst).group(1)
