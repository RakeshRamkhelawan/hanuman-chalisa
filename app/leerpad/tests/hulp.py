"""Testhulp voor het leerpad, ook gebruikt door de browsertest."""

from django.http import HttpResponse

from inhoud.models import SOORTEN, Laag, Vers


def kort(antwoord: HttpResponse) -> str:
    """De HTML met alle witruimte als één spatie: zo hangt een test niet af van de opmaak."""
    return " ".join(antwoord.content.decode().split())


def maak_vers(
    code: str, volgorde: int, station: int, transliteratie: str = "jaya hanumāna"
) -> Vers:
    vers = Vers.objects.create(
        code=code,
        volgorde=volgorde,
        station=station,
        devanagari="जय हनुमान",
        transliteratie=transliteratie,
        vertaling=f"Vertaling van {code}",
    )
    for soort in SOORTEN:
        Laag.objects.create(vers=vers, soort=soort, tekst=f"Tekst van {soort} bij {code}.")
    return vers
