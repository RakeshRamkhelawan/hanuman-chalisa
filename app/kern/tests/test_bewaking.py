import json
from collections import namedtuple
from datetime import UTC, datetime, timedelta

import pytest

import bewaking

Schijf = namedtuple("Schijf", "total used free")
NU = datetime.now(UTC)


def regel(niveau: str, minuten_geleden: int) -> str:
    tijd = (NU - timedelta(minutes=minuten_geleden)).isoformat(timespec="seconds")
    return json.dumps({"tijd": tijd, "niveau": niveau, "module": "x", "gebeurtenis": "y"}) + "\n"


def test_telt_alleen_recente_fouten_ook_van_gisteren(tmp_path):
    (tmp_path / "app.jsonl.1").write_text(regel("ERROR", 30) + regel("ERROR", 300))
    (tmp_path / "app.jsonl").write_text(
        regel("INFO", 5) + regel("CRITICAL", 5) + "geen json\n" + "[1]\n" + regel("WARNING", 1)
    )
    assert bewaking.fouten_sinds(tmp_path, NU - bewaking.VENSTER) == 2


@pytest.fixture
def meldingen(monkeypatch, tmp_path):
    monkeypatch.setenv("LOG_MAP", str(tmp_path))
    gedaan: list[tuple[str, str]] = []
    monkeypatch.setattr(
        bewaking, "meld", lambda achtervoegsel, naam: gedaan.append((achtervoegsel, naam))
    )
    monkeypatch.setattr(bewaking.shutil, "disk_usage", lambda pad: Schijf(100, 50, 50))
    return gedaan


def test_alles_in_orde_meldt_zich_gewoon(meldingen, tmp_path):
    (tmp_path / "app.jsonl").write_text(regel("INFO", 1))
    assert bewaking.main() == 0
    assert meldingen == [("", "BEWAKING_HEARTBEAT_URL")]


def test_fout_in_het_logboek_meldt_storing(meldingen, tmp_path):
    (tmp_path / "app.jsonl").write_text(regel("ERROR", 1))
    assert bewaking.main() == 1
    assert meldingen == [("/fail", "BEWAKING_HEARTBEAT_URL")]


def test_weinig_schijfruimte_meldt_storing(meldingen, monkeypatch):
    monkeypatch.setattr(bewaking.shutil, "disk_usage", lambda pad: Schijf(100, 90, 10))
    assert bewaking.main() == 1
    assert meldingen == [("/fail", "BEWAKING_HEARTBEAT_URL")]
