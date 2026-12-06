"""Gedeelde hulpmiddelen voor de kerntests."""

import importlib
import secrets

import pytest
from django.urls import clear_url_caches

import config.urls


def _laad_urls() -> None:
    importlib.reload(config.urls)
    clear_url_caches()


@pytest.fixture
def beheer_pad(settings):
    """Een willekeurig BEHEER_PAD; de URL's worden daarvoor opnieuw ingelezen, en na de test
    weer zonder beheerscherm."""
    settings.BEHEER_PAD = f"beheer-{secrets.token_hex(8)}"
    _laad_urls()
    yield f"/{settings.BEHEER_PAD}/"
    settings.BEHEER_PAD = ""
    _laad_urls()
