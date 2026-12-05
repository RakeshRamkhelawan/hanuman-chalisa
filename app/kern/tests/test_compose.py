from pathlib import Path

import pytest
import yaml

HOOFDMAP = Path(__file__).resolve().parents[3]
COMPOSE = yaml.safe_load((HOOFDMAP / "compose.yml").read_text(encoding="utf-8"))
DIENSTEN = COMPOSE["services"]
# Diensten die altijd draaien; die met een profiel (backup, bewaking) starten alleen op afroep.
BLIJVEND = {naam: dienst for naam, dienst in DIENSTEN.items() if "profiles" not in dienst}


@pytest.mark.eis("SEC-DAT-01")
def test_database_alleen_op_het_interne_netwerk():
    assert DIENSTEN["db"]["networks"] == ["intern"]
    assert COMPOSE["networks"]["intern"]["internal"] is True
    assert all("ports" not in dienst for dienst in DIENSTEN.values())


def test_app_draait_niet_als_root_en_alleen_lezen():
    regels = (HOOFDMAP / "Dockerfile").read_text(encoding="utf-8").splitlines()
    gebruikers = [r.split()[1] for r in regels if r.startswith("USER ")]
    assert gebruikers and gebruikers[-1] not in ("root", "0")
    assert DIENSTEN["app"]["read_only"] is True
    assert DIENSTEN["app"]["cap_drop"] == ["ALL"]


@pytest.mark.eis("NFR-ONH-06")
def test_elke_dienst_herstart_heeft_geheugengrens_en_gezondheidscheck():
    for naam, dienst in BLIJVEND.items():
        assert dienst["restart"] == "unless-stopped", naam
        assert dienst["mem_limit"] == "512m", naam  # E7 §1: app en database elk ≤ 512 MB
        assert "healthcheck" in dienst, naam
    assert "/gezond" in " ".join(DIENSTEN["app"]["healthcheck"]["test"])


@pytest.mark.eis("SEC-DAT-05")
@pytest.mark.parametrize("naam", ["backup", "bewaking"])
def test_beheertaken_alleen_op_afroep_niet_als_root_en_met_beperkt_geheugen(naam):
    dienst = DIENSTEN[naam]
    assert dienst["profiles"] == ["beheer"]
    assert dienst["image"] == DIENSTEN["app"]["image"]  # zelfde image, dus geen eigen Dockerfile
    assert dienst["read_only"] is True
    assert dienst["cap_drop"] == ["ALL"]
    assert dienst["mem_limit"] == "256m"
    assert "ports" not in dienst


def test_basisimages_hebben_een_vaste_versie():
    dockerfile = (HOOFDMAP / "Dockerfile").read_text(encoding="utf-8")
    assert "FROM python:3.13." in dockerfile
    assert DIENSTEN["db"]["image"].startswith("pgvector/pgvector:0.")
