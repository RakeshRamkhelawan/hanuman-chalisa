import secrets

import httpx
import pytest

from gids.tests.hulp import NepMistral
from inhoud.models import Vers
from leerpad.tests.hulp import maak_vers


@pytest.fixture
def nep_mistral(monkeypatch, settings) -> NepMistral:
    settings.MISTRAL_API_KEY = secrets.token_urlsafe(24)  # per run anders, nooit een echte
    nep = NepMistral()
    monkeypatch.setattr(httpx, "post", nep)
    return nep


@pytest.fixture
def vers(db) -> Vers:
    return maak_vers("D1", 1, 1)
