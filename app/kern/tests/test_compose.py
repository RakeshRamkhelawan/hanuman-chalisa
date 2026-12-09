import re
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
        assert int(dienst["mem_limit"].removesuffix("m")) <= 512, naam  # E7 §1: elk ≤ 512 MB
        assert "healthcheck" in dienst, naam
    assert "/gezond" in " ".join(DIENSTEN["app"]["healthcheck"]["test"])


@pytest.mark.eis("SEC-LOG-03")
def test_docker_logs_van_elke_blijvende_dienst_begrensd():
    """#154: zonder grens groeit `docker logs` tot de container opnieuw gemaakt wordt."""
    for naam, dienst in BLIJVEND.items():
        opties = dienst["logging"]["options"]
        assert dienst["logging"]["driver"] == "json-file", naam
        assert opties["max-size"].endswith("m") and int(opties["max-size"][:-1]) <= 10, naam
        assert int(opties["max-file"]) <= 3, naam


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


APP = HOOFDMAP / "app"
LOS = {"backup.py", "bewaking.py"}  # eigen diensten met een eigen lijst


def gelezen_variabelen() -> set[str]:
    """Elke omgevingsvariabele die de app zelf leest (niet de tests, niet backup of bewaking)."""
    patroon = re.compile(r"""os\.environ(?:\.get\(|\[)\s*["']([A-Z_]+)["']""")
    namen: set[str] = set()
    for pad in APP.rglob("*.py"):
        if "tests" in pad.parts or pad.name in LOS or pad.name == "manage.py":
            continue
        namen |= set(patroon.findall(pad.read_text(encoding="utf-8")))
    return namen


@pytest.mark.eis("SEC-DAT-05")
def test_elke_dienst_krijgt_alleen_de_eigen_geheimen():
    """#153 (review #55, L6): geen env_file meer; de superuser van de database alleen voor db."""
    for naam, dienst in DIENSTEN.items():
        assert "env_file" not in dienst, naam
        if naam != "db":
            assert "POSTGRES_PASSWORD" not in (dienst.get("environment") or {}), naam
    ontbreekt = (
        gelezen_variabelen() - set(DIENSTEN["app"]["environment"]) - {"DJANGO_SETTINGS_MODULE"}
    )
    assert not ontbreekt, f"zet in compose.yml bij app: {sorted(ontbreekt)}"
    assert "BACKUP_S3_GEHEIM" not in DIENSTEN["app"]["environment"]
    assert set(DIENSTEN["bewaking"]["environment"]) == {"BEWAKING_HEARTBEAT_URL"}


@pytest.mark.eis("SEC-DAT-05")
def test_app_gebruikt_een_eigen_databasegebruiker():
    """V13.2.2 (#153): de app en de back-up loggen in als hanuman_app, niet als superuser."""
    assert DIENSTEN["app"]["environment"]["DATABASE_URL"].startswith("postgres://hanuman_app:")
    assert DIENSTEN["backup"]["environment"]["PGUSER"] == "hanuman_app"
    assert "./deploy/db:/docker-entrypoint-initdb.d:ro" in DIENSTEN["db"]["volumes"]
    script = (HOOFDMAP / "deploy" / "db" / "app-gebruiker.sh").read_text(encoding="utf-8")
    assert "NOSUPERUSER" in script and "OWNER TO hanuman_app" in script


@pytest.mark.eis("SEC-DAT-01")
def test_alleen_de_proxy_komt_op_internet_en_alleen_naar_de_lijst():
    """V13.2.5, V12.3.1 (#153): app, back-up en bewaking zitten op afgesloten netwerken; `uit`
    draagt precies de namen uit zijn eigen lijst."""
    assert set(DIENSTEN["app"]["networks"]) == {"intern", "web"}
    assert COMPOSE["networks"]["web"]["external"] is True
    assert COMPOSE["networks"]["web"]["name"].endswith("hanumanchalisa-web}")
    for naam in ("backup", "bewaking", "db"):
        assert DIENSTEN[naam]["networks"] == ["intern"], naam
    uit = DIENSTEN["uit"]
    assert set(uit["networks"]) == {"intern", "uitgaand"}
    assert uit["read_only"] is True and uit["cap_drop"] == ["ALL"] and uit["user"] != "0"
    conf = (HOOFDMAP / "deploy" / "uit" / "nginx.conf").read_text(encoding="utf-8")
    lijst = set(re.findall(r"^\s+([a-z0-9.-]+\.[a-z]+)\s+\1:443;", conf, re.MULTILINE))
    lijst |= set(re.findall(r"default ([a-z0-9.-]+):587;", conf))
    assert set(uit["networks"]["intern"]["aliases"]) == lijst
    assert DIENSTEN["app"]["environment"]["PROXY_ADRES"] == "172.30.53.2"
