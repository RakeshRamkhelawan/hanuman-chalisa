import pytest
from django.db import OperationalError

from config.settings.base import database_uit_url


@pytest.mark.eis("FR-OPN-04")
@pytest.mark.django_db
def test_gezond_geeft_ok_als_database_werkt(client):
    antwoord = client.get("/gezond")
    assert antwoord.status_code == 200
    assert antwoord.content == b"ok"
    assert "no-cache" in antwoord["Cache-Control"]


@pytest.mark.eis("FR-OPN-04")
@pytest.mark.django_db
def test_gezond_geeft_503_als_database_weg_is(client, monkeypatch):
    def kapot(*args, **kwargs):
        raise OperationalError("database weg")

    monkeypatch.setattr("django.db.backends.utils.CursorWrapper.execute", kapot)
    antwoord = client.get("/gezond")
    assert antwoord.status_code == 503
    assert antwoord.content == b"fout"


@pytest.mark.eis("FR-OPN-04")
def test_gezond_weigert_post(client):
    assert client.post("/gezond").status_code == 405


def test_database_uit_url():
    instellingen = database_uit_url("postgres://gebruiker:ge%40heim@db:5433/hanuman")
    assert instellingen["NAME"] == "hanuman"
    assert instellingen["USER"] == "gebruiker"
    assert instellingen["PASSWORD"] == "ge@heim"
    assert instellingen["HOST"] == "db"
    assert instellingen["PORT"] == "5433"


def test_database_uit_url_weigert_andere_database():
    with pytest.raises(ValueError):
        database_uit_url("sqlite:///db.sqlite3")
