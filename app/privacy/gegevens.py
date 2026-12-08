"""Rechten van de student (ADR 0008): alle eigen gegevens ophalen (FR-PRV-01) en het account met
alles erop verwijderen (FR-PRV-02/03/05)."""

from typing import Any

from django.contrib.sessions.models import Session
from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone

from accounts.models import BekendApparaat, Gebruiker
from begeleiding.models import Notitie, Opdracht, Reactie
from feedback.models import Feedback
from gids.models import Bericht, Dagteller
from kern.beveiliging import Soort, log
from kern.models import Beveiligingslog
from leerpad.models import VersAfgerond, Voortgang
from meldingen.models import Uitgaand
from oefenen.models import Leerkaart, Poging, Resultaat
from privacy.models import Verwijderd
from reciteren.models import Logregel
from reflecties.models import Reflectie

ACCOUNT = [
    "naam", "email", "rol", "herkomst", "aangemaakt", "last_login", "laatst_actief",
    "email_bevestigd", "leeftijd_bevestigd", "toestemming_op", "toestemming_versie",
    "gids_toestemming_op", "begeleider__naam",
]  # fmt: skip


def _onderdelen(g: Gebruiker) -> list[tuple[str, QuerySet[Any], list[str]]]:
    """Per tabel de rijen van deze student en de velden die erin gaan. Geheimen (wachtwoord,
    tokens, herstelcodes, de sleutel van tweestapsverificatie) gaan nooit mee."""
    return [
        ("reflecties", Reflectie.objects.filter(gebruiker=g),
         ["vers__code", "tekst", "gedeeld", "gedeeld_op", "aangemaakt", "gewijzigd"]),
        ("reacties van je leraar", Reactie.objects.filter(reflectie__gebruiker=g),
         ["reflectie__vers__code", "schrijver__naam", "tekst", "aangemaakt", "gelezen_op"]),
        # Notities over de student vallen onder het inzagerecht (AVG art. 15; besluit Loes, #148).
        ("notities van je leraar", Notitie.objects.filter(student=g),
         ["schrijver__naam", "tekst", "aangemaakt"]),
        ("opdrachten", Opdracht.objects.filter(student=g),
         ["vers__code", "station", "toelichting", "streefdatum", "schrijver__naam",
          "aangemaakt", "gelezen_op", "afgerond_op"]),
        ("gesprekken met de gids", Bericht.objects.filter(gesprek__gebruiker=g),
         ["gesprek__vers__code", "rol", "tekst", "geweigerd", "aangemaakt"]),
        ("gidsvragen per dag", Dagteller.objects.filter(gebruiker=g), ["datum", "aantal"]),
        ("gelezen lagen", Voortgang.objects.filter(gebruiker=g),
         ["vers__code", "soort", "gelezen_op"]),
        ("afgeronde verzen", VersAfgerond.objects.filter(gebruiker=g),
         ["vers__code", "afgerond_op"]),
        ("oefenpogingen", Poging.objects.filter(gebruiker=g),
         ["station", "afgerond", "aangemaakt"]),
        ("oefenantwoorden", Resultaat.objects.filter(gebruiker=g),
         ["oefenvraag__vraag", "gekozen", "goed", "aangemaakt"]),
        ("leerkaarten", Leerkaart.objects.filter(gebruiker=g), ["woord__woord", "status"]),
        ("reciteerlogboek", Logregel.objects.filter(gebruiker=g), ["datum", "aantal", "notitie"]),
        ("feedback", Feedback.objects.filter(gebruiker=g),
         ["vers__code", "tekst", "status", "notitie_leraar", "aangemaakt"]),
        ("bekende apparaten", BekendApparaat.objects.filter(gebruiker=g), ["eerst_gezien"]),
        ("beveiligingslog", Beveiligingslog.objects.filter(gebruiker_id=g.pk),
         ["gebeurtenis", "ip", "aangemaakt"]),
    ]  # fmt: skip


# Tabellen met een verwijzing naar een gebruiker die niet in de download staan, met de reden. Een
# test eist dat elke verwijzing hier of in _onderdelen staat: een nieuwe tabel valt niet stil weg.
NIET_IN_DOWNLOAD = {
    "accounts.Token": "eenmalige links: een geheim",
    "accounts.Herstelcode": "herstelcodes van tweestapsverificatie: een geheim",
    "otp_totp.TOTPDevice": "de sleutel van tweestapsverificatie: een geheim",
    "admin.LogEntry": "alleen voor de beheerder",
    "gids.Gesprek": "staat erin via 'gesprekken met de gids': elk bericht noemt zijn vers",
}


def gegevens(gebruiker: Gebruiker) -> dict[str, Any]:
    """FR-PRV-01: alles van deze student, niets van een ander."""
    account = Gebruiker.objects.filter(pk=gebruiker.pk).values(*ACCOUNT).get()
    return {
        "account": account,
        **{naam: list(rijen.values(*velden)) for naam, rijen, velden in _onderdelen(gebruiker)},
    }


def verwijder(gebruiker: Gebruiker, reden: str) -> None:
    """FR-PRV-02/03: het account en alles erop, in één keer. Wat met CASCADE aan het account hangt,
    gaat mee; mails in de wachtrij en sessies niet, die gaan hier apart. Het beveiligingslog houdt
    de gebeurtenissen, zonder koppeling aan wie. Het kenmerk komt op de lijst (FR-PRV-05).
    Log de student eerst uit: anders schrijft `log` het nummer van het verzoek alsnog op."""
    pk, sleutel = gebruiker.pk, str(gebruiker.pk)
    with transaction.atomic():
        Verwijderd.objects.get_or_create(kenmerk=gebruiker.kenmerk)
        Uitgaand.objects.filter(aan__iexact=gebruiker.email).delete()
        Beveiligingslog.objects.filter(gebruiker_id=pk).update(gebruiker_id=None)
        # shortcut: elke sessie wordt gelezen; prima bij honderden, een index bij veel meer.
        for sessie in Session.objects.filter(expire_date__gt=timezone.now()):
            if sessie.get_decoded().get("_auth_user_id") == sleutel:
                sessie.delete()
        gebruiker.delete()
    log(Soort.ACCOUNT_VERWIJDERD, reden=reden)
