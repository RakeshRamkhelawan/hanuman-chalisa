"""De lagen per vers in skill/lagen/ (ADR 0034): juiste verzen per station, zes lagen per vers."""

import pytest

from inhoud.models import SOORTEN
from inhoud.skill import SKILL
from inhoud.skill import lees_lagen as lees

MAP = SKILL / "lagen"
STATIONS = {
    1: ["D1", "D2", "1", "2", "3", "4", "5"],
    2: [str(n) for n in range(6, 11)],
    3: [str(n) for n in range(11, 16)],
    4: [str(n) for n in range(16, 21)],
    5: [str(n) for n in range(21, 31)],
    6: [*(str(n) for n in range(31, 41)), "SD"],
}


def test_stationsindeling_dekt_alle_43_verzen_een_keer():
    alle = [code for verzen in STATIONS.values() for code in verzen]
    assert len(alle) == len(set(alle)) == 43


@pytest.mark.eis("FR-VRS-02")
@pytest.mark.parametrize("pad", sorted(MAP.glob("station-*.md")), ids=lambda p: p.stem)
def test_elk_vers_heeft_zes_lagen_met_oefening(pad):
    verzen = lees(pad)
    assert list(verzen) == STATIONS[int(pad.stem.removeprefix("station-"))]
    for code, lagen in verzen.items():
        assert list(lagen) == SOORTEN, code
        for soort, tekst in lagen.items():
            kenmerken = (
                ["**Om mee te zitten:**", "**Om te herhalen:**"]
                if soort == "stilte"
                else ["**Even doen:**"]
            )
            assert all(k in tekst for k in kenmerken), f"{code} {soort}"
