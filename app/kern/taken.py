"""Achtergrondtaken in het logboek (ADR 0033): per run één regel met uitkomst en duur.

Een taak die elke minuut draait en niets te doen had, schrijft op DEBUG (niet in het logboek);
een mislukte taak schrijft een ERROR met alleen de soort fout, en die ziet de bewaking.
"""

import logging
import time
from collections import Counter
from collections.abc import Generator
from contextlib import contextmanager

logger = logging.getLogger("taken")


@contextmanager
def taak(naam: str) -> Generator[Counter[str]]:
    uitkomst: Counter[str] = Counter()
    begin = time.monotonic()
    try:
        yield uitkomst
    except Exception as fout:
        logger.error("taak %s mislukt: %s", naam, type(fout).__name__)
        raise
    samenvatting = ", ".join(f"{soort}: {n}" for soort, n in sorted(uitkomst.items()))
    niveau = logging.INFO if uitkomst else logging.DEBUG
    duur = time.monotonic() - begin
    logger.log(niveau, "taak %s klaar in %.1f s: %s", naam, duur, samenvatting or "niets te doen")
