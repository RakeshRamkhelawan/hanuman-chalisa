import contextlib
import ipaddress
import time
from collections.abc import Callable

from django.conf import settings
from django.core.cache import cache
from django.http import HttpRequest, HttpResponse
from django.utils.translation import gettext as _


def snelheidslimiet(
    get_response: Callable[[HttpRequest], HttpResponse],
) -> Callable[[HttpRequest], HttpResponse]:
    """SEC-SRV-02, ADR 0029: per IP-adres hoogstens SNELHEIDSLIMIET_PER_MINUUT per minuut."""

    def middleware(request: HttpRequest) -> HttpResponse:
        if request.path == "/gezond":
            return get_response(request)
        # Caddy zet de laatste waarde van X-Forwarded-For; de app is alleen via Caddy bereikbaar.
        doorgestuurd = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[-1].strip()
        ip = doorgestuurd or request.META.get("REMOTE_ADDR", "")
        if ":" in ip:  # IPv6: één aansluiting heeft een heel /64-blok, dus tel per blok
            with contextlib.suppress(ValueError):
                ip = str(ipaddress.ip_network(f"{ip}/64", strict=False))
        sleutel = f"snelheid:{ip}:{int(time.time() // 60)}"
        # shortcut: tellen in de databasecache is niet atomair; bij gelijktijdige verzoeken kan
        # een telling wegvallen. Goed genoeg voor een grens van 300; anders een eigen tabel met F().
        if cache.add(sleutel, 1, 60):
            aantal = 1
        else:
            try:
                aantal = cache.incr(sleutel)
            except ValueError:  # net verlopen
                cache.set(sleutel, 1, 60)
                aantal = 1
        if aantal > settings.SNELHEIDSLIMIET_PER_MINUUT:
            antwoord = HttpResponse(
                _("Te veel verzoeken. Probeer het over een minuut opnieuw."),
                status=429,
                content_type="text/plain; charset=utf-8",
            )
            antwoord["Retry-After"] = "60"
            return antwoord
        return get_response(request)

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
