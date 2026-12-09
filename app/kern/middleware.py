import base64
import contextlib
import hmac
import ipaddress
import time
import uuid
from collections.abc import Callable

from django.conf import settings
from django.db import connection
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils.translation import gettext as _

from kern import beveiliging
from kern.beheer import beheer
from kern.logboek import VERZOEK, klant_ip


class Rechtencontrole:
    """SEC-TOE-01: alles standaard dicht. Een view zonder regel uit kern.rechten bestaat niet (404).
    Het beheerscherm heeft zijn eigen controle (Beheer.admin_view) en is daarom uitgezonderd."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        return self.get_response(request)

    def process_view(
        self, request: HttpRequest, view_func: Callable, view_args: list, view_kwargs: dict
    ) -> None:
        if hasattr(view_func, "regel"):
            return
        # Alleen de site `beheer`: een Django-naamruimte is uniek binnen de URL's.
        if request.resolver_match and request.resolver_match.namespace == beheer.name:
            return
        raise Http404


def verzoek_logboek(
    get_response: Callable[[HttpRequest], HttpResponse],
) -> Callable[[HttpRequest], HttpResponse]:
    """SEC-LOG-02: elke logregel binnen een verzoek krijgt verzoeknummer, gebruiker en kort IP."""

    def middleware(request: HttpRequest) -> HttpResponse:
        request.logboek_nummer = uuid.uuid4().hex[:12]  # type: ignore[attr-defined]
        teken = VERZOEK.set(request)
        try:
            return get_response(request)
        finally:
            VERZOEK.reset(teken)

    return middleware


def onderhoudsmodus(
    get_response: Callable[[HttpRequest], HttpResponse],
) -> Callable[[HttpRequest], HttpResponse]:
    """NFR-BES-05: nette melding met 503 zolang ONDERHOUDSMODUS aan staat, behalve /gezond."""

    def middleware(request: HttpRequest) -> HttpResponse:
        if not settings.ONDERHOUDSMODUS or request.path == "/gezond":
            return get_response(request)
        antwoord = render(request, "kern/onderhoud.html", status=503)
        antwoord["Retry-After"] = "600"
        # Gepland, geen fout: anders schrijft Django elke 503 als ERROR en gaat de bewaking af.
        antwoord._has_been_logged = True  # type: ignore[attr-defined]
        return antwoord

    return middleware


def _tel(sleutel: str, minuut: int) -> int:
    """Telt dit verzoek in één atomaire databasevraag (ADR 0037) en geeft het aantal in deze
    minuut. Bij de eerste van een nieuwe minuut gaan oude regels weg; SKIP LOCKED wacht niet op
    andere verzoeken, dus twee verzoeken houden elkaar nooit vast."""
    with connection.cursor() as cursor:
        cursor.execute(
            """INSERT INTO kern_snelheidsteller (sleutel, minuut, aantal, aangemaakt, gewijzigd)
            VALUES (%s, %s, 1, now(), now())
            ON CONFLICT (sleutel) DO UPDATE SET
                aantal = CASE WHEN kern_snelheidsteller.minuut = EXCLUDED.minuut
                    THEN kern_snelheidsteller.aantal + 1 ELSE 1 END,
                minuut = EXCLUDED.minuut, gewijzigd = now()
            RETURNING aantal""",
            [sleutel, minuut],
        )
        aantal: int = cursor.fetchone()[0]
        if aantal == 1:
            cursor.execute(
                """DELETE FROM kern_snelheidsteller WHERE sleutel IN (
                    SELECT sleutel FROM kern_snelheidsteller WHERE minuut < %s
                    FOR UPDATE SKIP LOCKED)""",
                [minuut],
            )
    return aantal


def snelheidslimiet(
    get_response: Callable[[HttpRequest], HttpResponse],
) -> Callable[[HttpRequest], HttpResponse]:
    """SEC-SRV-02, ADR 0029: per IP-adres hoogstens SNELHEIDSLIMIET_PER_MINUUT per minuut."""

    def middleware(request: HttpRequest) -> HttpResponse:
        if request.path == "/gezond":
            return get_response(request)
        ip = klant_ip(request)
        if ":" in ip:  # IPv6: één aansluiting heeft een heel /64-blok, dus tel per blok
            with contextlib.suppress(ValueError):
                ip = str(ipaddress.ip_network(f"{ip}/64", strict=False))
        aantal = _tel(ip, int(time.time() // 60))
        if aantal > settings.SNELHEIDSLIMIET_PER_MINUUT:
            if aantal == settings.SNELHEIDSLIMIET_PER_MINUUT + 1:  # één regel per minuut per adres
                beveiliging.log(beveiliging.Soort.SNELHEIDSLIMIET)
            antwoord = HttpResponse(
                _("Te veel verzoeken. Probeer het over een minuut opnieuw."),
                status=429,
                content_type="text/plain; charset=utf-8",
            )
            antwoord["Retry-After"] = "60"
            return antwoord
        return get_response(request)

    return middleware


def geen_nultekens(
    get_response: Callable[[HttpRequest], HttpResponse],
) -> Callable[[HttpRequest], HttpResponse]:
    """SEC-INV-01: PostgreSQL weigert een nulteken in tekst; zonder deze controle werd dat een
    serverfout (500) bij elke zoekvraag met invoer uit het adres of een formulier (ZAP, #54)."""

    def middleware(request: HttpRequest) -> HttpResponse:
        velden = [*request.GET.lists(), *request.POST.lists()]
        if "\x00" in request.path or any(
            "\x00" in sleutel or any("\x00" in w for w in waarden) for sleutel, waarden in velden
        ):
            return HttpResponse(
                _("Ongeldig teken in het verzoek."),
                status=400,
                content_type="text/plain; charset=utf-8",
            )
        return get_response(request)

    return middleware


def testomgeving_wachtwoord(
    get_response: Callable[[HttpRequest], HttpResponse],
) -> Callable[[HttpRequest], HttpResponse]:
    """ADR 0030: extra wachtwoord (HTTP Basic) op de testomgeving, behalve voor /gezond."""

    def middleware(request: HttpRequest) -> HttpResponse:
        wachtwoord = settings.TESTOMGEVING_WACHTWOORD
        if not wachtwoord or request.path == "/gezond":
            return get_response(request)
        soort, _spatie, waarde = request.META.get("HTTP_AUTHORIZATION", "").partition(" ")
        try:
            gegeven = base64.b64decode(waarde, validate=True).decode().partition(":")[2]
        except ValueError:  # geen geldige base64 of geen UTF-8
            gegeven = ""
        if soort.lower() == "basic" and hmac.compare_digest(gegeven.encode(), wachtwoord.encode()):
            return get_response(request)
        antwoord = HttpResponse(
            _("Deze testomgeving vraagt om een extra wachtwoord."),
            status=401,
            content_type="text/plain; charset=utf-8",
        )
        antwoord["WWW-Authenticate"] = 'Basic realm="Testomgeving", charset="UTF-8"'
        return antwoord

    return middleware


def permissions_policy(
    get_response: Callable[[HttpRequest], HttpResponse],
) -> Callable[[HttpRequest], HttpResponse]:
    """SEC-HDR-03: camera, microfoon en locatie uit (Django 5.2 heeft daar geen instelling voor)."""

    def middleware(request: HttpRequest) -> HttpResponse:
        response = get_response(request)
        response.setdefault("Permissions-Policy", settings.PERMISSIONS_POLICY)
        return response

    return middleware
