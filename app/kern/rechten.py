"""Rechtencontrole op één plek (E2 §3 "Rechten", SEC-TOE-01/02, ADR 0007).

Elke view is standaard dicht: de middleware `kern.middleware.Rechtencontrole` weigert een view
zonder regel met 404. Een view gaat open met één van de regels hieronder; die zet `view.regel` en
dwingt de regel ook af.
"""

from collections.abc import Callable
from functools import wraps
from typing import Any

from django.conf import settings
from django.contrib.auth import logout
from django.contrib.auth.views import redirect_to_login
from django.db.models import Model, QuerySet
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django_otp import user_has_device

from accounts.models import Gebruiker
from kern.beveiliging import Soort, log

View = Callable[..., HttpResponse]


def openbaar(view: View) -> View:
    """Iedereen, ook zonder account."""
    view.regel = "openbaar"  # type: ignore[attr-defined]
    return view


def ingelogd(view: View) -> View:
    """Ingelogd en e-mail bevestigd. Anoniem gaat naar inloggen met ?next=; wie niet bevestigd
    is, wordt uitgelogd en gaat naar inloggen."""

    @wraps(view)
    def inner(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not request.user.email_bevestigd:
            logout(request)
            return redirect(settings.LOGIN_URL)
        return view(request, *args, **kwargs)

    inner.regel = "ingelogd"  # type: ignore[attr-defined]
    return inner


def leraar(view: View) -> View:
    """Ingelogd, bevestigd en rol leraar of beheerder. Voor ieder ander bestaat het adres niet
    (404). Een leraar zonder tweestapsverificatie ziet geen studentgegevens (ADR 0035)."""

    @wraps(view)
    def inner(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        gebruiker = request.user
        if not (gebruiker.is_authenticated and gebruiker.email_bevestigd and gebruiker.is_leraar):
            if gebruiker.is_authenticated:  # anoniem niet: dat zijn vooral robots
                log(Soort.TOEGANG_GEWEIGERD)
            raise Http404
        # Ook de beheerder: die mag het meest (review #55, H2).
        if not user_has_device(gebruiker, confirmed=True):
            return render(request, "kern/tweestap_nodig.html", status=403)
        return view(request, *args, **kwargs)

    inner.regel = "leraar"  # type: ignore[attr-defined]
    return inner


def eigen_of_404[M: Model](
    queryset: QuerySet[M], gebruiker: Any, veld: str = "gebruiker", **zoek: Any
) -> M:
    """SEC-TOE-02: het object van deze gebruiker; "niet van jou" is hetzelfde als "bestaat niet".
    Bestaat het wel, maar van een ander, dan komt dat in het beveiligingslog (SEC-LOG-01)."""
    try:
        return get_object_or_404(queryset, **{veld: gebruiker}, **zoek)
    except Http404:
        if queryset.filter(**zoek).exists():
            # `gebruiker` kan ook een e-mailadres zijn (veld="gebruiker__email"): niet loggen.
            persoon = gebruiker if isinstance(gebruiker, Gebruiker) else None
            log(Soort.TOEGANG_GEWEIGERD, persoon, object=queryset.model._meta.label)
        raise
