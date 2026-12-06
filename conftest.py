"""Legt per test de eisen (@pytest.mark.eis) en de uitkomst vast voor `make eisen` (E6)."""

import json
from collections.abc import Generator
from pathlib import Path

import pluggy
import pytest

pytest_plugins = ["kern.tests.toegang"]  # student A, student B en leraar voor alle apps

_uitkomsten: dict[str, dict] = {}


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--eisen-rapport", help="Schrijf eisen en uitkomsten per test naar dit JSON-bestand"
    )


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item, call: pytest.CallInfo[None]
) -> Generator[None, pluggy.Result[pytest.TestReport]]:  # noqa: ARG001
    rapport = (yield).get_result()
    eisen = [eis for marker in item.iter_markers("eis") for eis in marker.args]
    if eisen and (rapport.when == "call" or rapport.outcome != "passed"):
        vorige = _uitkomsten.get(item.nodeid, {}).get("uitkomst")
        uitkomst = "failed" if "failed" in (vorige, rapport.outcome) else rapport.outcome
        _uitkomsten[item.nodeid] = {"eisen": eisen, "uitkomst": uitkomst}


def pytest_sessionfinish(session: pytest.Session) -> None:
    pad = session.config.getoption("--eisen-rapport")
    if pad:
        Path(pad).write_text(json.dumps(_uitkomsten, indent=1), encoding="utf-8")
