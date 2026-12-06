import pytest

from inhoud.models import Vers
from leerpad.tests.hulp import maak_vers


@pytest.fixture
def verzen(db) -> dict[str, Vers]:
    """Een kleine Chalisa: twee doha's in station 1, vers 6 in station 2, de slotdoha in 6."""
    return {
        code: maak_vers(code, volgorde, station)
        for code, volgorde, station in [("D1", 1, 1), ("D2", 2, 1), ("6", 8, 2), ("SD", 43, 6)]
    }
