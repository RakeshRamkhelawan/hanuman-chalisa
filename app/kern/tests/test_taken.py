"""Achtergrondtaken in het logboek (ADR 0033)."""

import logging

import pytest

from kern.taken import taak


def test_taak_met_uitkomst_schrijft_een_regel(caplog):
    caplog.set_level(logging.DEBUG, logger="taken")
    with taak("proef") as uitkomst:
        uitkomst["verstuurd"] += 2
    [regel] = caplog.records
    assert regel.levelno == logging.INFO
    assert regel.getMessage().startswith("taak proef klaar in ")
    assert regel.getMessage().endswith(": verstuurd: 2")


def test_taak_zonder_werk_blijft_uit_het_logboek(caplog):
    caplog.set_level(logging.DEBUG, logger="taken")
    with taak("proef"):
        pass
    assert [r.levelno for r in caplog.records] == [logging.DEBUG]


def test_mislukte_taak_schrijft_alleen_de_soort_fout(caplog):
    with pytest.raises(KeyError), taak("proef"):
        raise KeyError("geheim@voorbeeld.test")
    assert [r.getMessage() for r in caplog.records] == ["taak proef mislukt: KeyError"]
