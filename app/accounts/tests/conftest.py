"""Gedeelde hulpmiddelen voor de accounttests."""

import time

import pytest


class Klok:
    """Vervangt time.time, zodat een test wachttijden kan overslaan. Let op: code die
    `from time import time` doet (zoals django_otp.oath) ziet deze klok niet."""

    def __init__(self) -> None:
        self.nu = time.time()

    def __call__(self) -> float:
        return self.nu

    def verder(self, seconden: float) -> None:
        self.nu += seconden


@pytest.fixture
def klok(monkeypatch) -> Klok:
    klok = Klok()
    monkeypatch.setattr(time, "time", klok)
    return klok
