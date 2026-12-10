import base64
import hashlib
import os
import time
from datetime import UTC, datetime
from pathlib import Path

import pytest

import backup

DAG = 24 * 3600


@pytest.fixture(autouse=True)
def instellingen(monkeypatch, tmp_path):
    for naam, waarde in {
        "OMGEVING": "test",
        "BACKUP_MAP": str(tmp_path),
        "BACKUP_AGE_ONTVANGER": "age1verzonnenopenbaresleutel",
        "BACKUP_S3_URL": "https://s3.example.test/emmer",
        "BACKUP_S3_REGIO": "de",
        "BACKUP_S3_SLEUTEL": "verzonnen-sleutel",
        "BACKUP_S3_GEHEIM": "verzonnen-geheim",
        "BACKUP_HEARTBEAT_URL": "https://heartbeat.example.test/abc",
        "LOG_MAP": str(tmp_path / "geen-logs"),
    }.items():
        monkeypatch.setenv(naam, waarde)


def bestand(map_: Path, naam: str, leeftijd_dagen: float, inhoud: bytes = b"x") -> Path:
    pad = map_ / naam
    pad.write_bytes(inhoud)
    moment = time.time() - leeftijd_dagen * DAG
    os.utime(pad, (moment, moment))
    return pad


@pytest.mark.eis("NFR-BES-02")
def test_opruimen_haalt_alleen_oude_kopieen_van_deze_omgeving_weg(tmp_path):
    oud = bestand(tmp_path, "test-20261120T023000Z.dump.age", 8)
    recent = bestand(tmp_path, "test-20261201T023000Z.dump.age", 6)
    andere_omgeving = bestand(tmp_path, "prod-20261120T023000Z.dump.age", 30)
    ander_bestand = bestand(tmp_path, "notitie.txt", 30)
    assert backup.ruim_op(tmp_path, time.time()) == [oud]
    assert not oud.exists()
    assert recent.exists() and andere_omgeving.exists() and ander_bestand.exists()


def nep_dump(grootte: int):
    def maak(map_: Path, nu: datetime) -> Path:
        pad = map_ / f"test-{nu:%Y%m%dT%H%M%SZ}.dump.age"
        pad.write_bytes(b"0" * grootte)
        return pad

    return maak


@pytest.fixture
def stappen(monkeypatch):
    gedaan: list[str] = []
    monkeypatch.setattr(backup, "upload", lambda pad: gedaan.append("upload"))
    monkeypatch.setattr(
        backup, "meld", lambda achtervoegsel="": gedaan.append(f"meld{achtervoegsel}")
    )
    monkeypatch.setattr(
        backup, "leg_vast", lambda gelukt, grootte=0: gedaan.append(f"vast {gelukt} {grootte}")
    )
    return gedaan


@pytest.mark.eis("NFR-BES-02")
def test_geslaagde_back_up_uploadt_ruimt_op_en_meldt_zich(monkeypatch, tmp_path, stappen):
    oud = bestand(tmp_path, "test-20261120T023000Z.dump.age", 8)
    monkeypatch.setattr(backup, "maak_dump", nep_dump(5000))
    assert backup.main() == 0
    assert stappen == ["upload", "vast True 5000", "meld"]
    assert not oud.exists()


def test_verdacht_kleine_dump_meldt_fout_en_gaat_niet_naar_de_opslag(
    monkeypatch, tmp_path, stappen
):
    oud = bestand(tmp_path, "test-20261120T023000Z.dump.age", 8)
    monkeypatch.setattr(backup, "maak_dump", nep_dump(10))
    assert backup.main() == 1
    assert stappen == ["vast False 0", "meld/fail"]
    assert oud.exists()  # bij een fout wordt niets lokaal weggegooid


def test_mislukte_upload_meldt_fout_en_bewaart_oude_kopieen(monkeypatch, tmp_path, stappen):
    oud = bestand(tmp_path, "test-20261120T023000Z.dump.age", 8)
    monkeypatch.setattr(backup, "maak_dump", nep_dump(5000))

    def kapot(pad):
        raise OSError("opslag onbereikbaar")

    monkeypatch.setattr(backup, "upload", kapot)
    assert backup.main() == 1
    assert stappen == ["vast False 0", "meld/fail"]
    assert oud.exists()


@pytest.mark.eis("SEC-DAT-05")
def test_upload_met_content_md5_en_sleutel_niet_als_argument(monkeypatch, tmp_path):
    pad = bestand(tmp_path, "test-20261205T023000Z.dump.age", 0, b"versleutelde inhoud")
    aanroep = {}
    monkeypatch.setattr(
        backup.subprocess, "run", lambda args, **kw: aanroep.update(args=args, **kw)
    )
    backup.upload(pad)
    args = aanroep["args"]
    md5 = base64.b64encode(
        hashlib.md5(b"versleutelde inhoud", usedforsecurity=False).digest()
    ).decode()
    assert f"Content-MD5: {md5}" in args
    assert args[-1] == "https://s3.example.test/emmer/test-20261205T023000Z.dump.age"
    assert "aws:amz:de:s3" in args
    assert not any("verzonnen-geheim" in a for a in args)
    assert b"verzonnen-sleutel:verzonnen-geheim" in aanroep["input"]
    assert aanroep["check"] is True


@pytest.mark.eis("FR-LER-13")
def test_backupronde_via_psql_variabelen_en_fout_blijft_binnen(monkeypatch):
    aanroep = {}

    def run(args, **kw):
        aanroep.update(args=args, **kw)
        raise backup.subprocess.CalledProcessError(1, args)

    monkeypatch.setattr(backup.subprocess, "run", run)
    backup.leg_vast(gelukt=True, grootte=982563)  # geen uitzondering: de back-up gaat door
    assert aanroep["args"][-4:] == ["-v", "gelukt=true", "-v", "grootte=982563"]
    assert b":gelukt, :grootte" in aanroep["input"]


class KapotteDump:
    stdout = None

    def __init__(self, *args, **kwargs):
        pass

    def wait(self) -> int:
        return 1


@pytest.mark.eis("SEC-DAT-02")
def test_mislukte_dump_laat_geen_back_up_achter(monkeypatch, tmp_path):
    monkeypatch.setattr(backup.subprocess, "Popen", KapotteDump)
    monkeypatch.setattr(backup.subprocess, "run", lambda *a, **kw: type("R", (), {"returncode": 0}))
    with pytest.raises(RuntimeError):
        backup.maak_dump(tmp_path, datetime(2026, 12, 5, 2, 30, tzinfo=UTC))
    assert list(tmp_path.iterdir()) == []


def test_heartbeat_alleen_over_https(monkeypatch):
    monkeypatch.setenv("BACKUP_HEARTBEAT_URL", "http://heartbeat.example.test/abc")
    with pytest.raises(ValueError):
        backup.meld()


def nep_age(aanroepen: list):
    def run(args, **kwargs):
        aanroepen.append(args)
        Path(args[args.index("--output") + 1]).write_bytes(b"versleuteld")

    return run


@pytest.mark.eis("SEC-LOG-05")
def test_logboek_van_gisteren_gaat_versleuteld_naar_de_opslag(monkeypatch, tmp_path):
    logmap, werk = tmp_path / "logs", tmp_path / "werk"
    logmap.mkdir()
    werk.mkdir()
    bron = bestand(logmap, "app.jsonl.1", 1, b'{"bericht": "x"}\n')
    aanroepen: list = []
    geupload: list = []
    monkeypatch.setattr(backup.subprocess, "run", nep_age(aanroepen))
    monkeypatch.setattr(backup, "upload", lambda pad: geupload.append((pad.name, pad.read_bytes())))

    backup.kopieer_log(logmap, werk)
    dag = datetime.fromtimestamp(bron.stat().st_mtime, UTC)
    assert geupload == [(f"test-log-{dag:%Y%m%d}.jsonl.age", b"versleuteld")]
    assert aanroepen[0][:3] == ["/usr/bin/age", "--recipient", "age1verzonnenopenbaresleutel"]
    assert aanroepen[0][-1] == str(bron)
    assert list(werk.iterdir()) == []  # de versleutelde kopie blijft niet achter
    assert backup.kopieer_log(tmp_path / "leeg", werk) is None  # gisteren niets gelogd


def test_mislukte_logkopie_meldt_een_fout(monkeypatch, tmp_path, stappen):
    logmap = tmp_path / "geen-logs"
    logmap.mkdir()
    bestand(logmap, "app.jsonl.1", 1)
    monkeypatch.setattr(backup, "maak_dump", nep_dump(5000))

    def kapot(args, **kwargs):
        raise OSError("age ontbreekt")

    monkeypatch.setattr(backup.subprocess, "run", kapot)
    assert backup.main() == 1
    assert stappen == ["upload", "vast False 0", "meld/fail"]
