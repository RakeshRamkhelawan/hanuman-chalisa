"""Het beheerscherm (E7: `/<BEHEER_PAD>/`, SEC-TOE-04). Een eigen site in plaats van `admin.site`,
op het pad uit BEHEER_PAD (config/urls.py).

Alleen een ingelogde leraar komt erin; voor ieder ander bestaat het adres niet (404). Inloggen gaat
via de eigen inlogpagina. Wie er 30 minuten niet het wachtwoord heeft bevestigd, doet dat eerst
opnieuw op een eigen pagina.
"""

import time
from collections.abc import Callable
from functools import update_wrapper
from typing import Any

from django import forms
from django.contrib.admin import AdminSite
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import URLPattern, URLResolver, path, reverse
from django.utils.decorators import method_decorator
from django.utils.http import url_has_allowed_host_and_scheme, urlencode
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters
from django_otp import user_has_device

from accounts import afremmen
from accounts.views import uitloggen
from kern.beveiliging import Soort, log
from kern.logboek import klant_ip

BEVESTIGD = "beheer_bevestigd"  # sessiesleutel: tijdstip (time.time) van de laatste bevestiging
GELDIG = 30 * 60


class BevestigFormulier(forms.Form):
    wachtwoord = forms.CharField(
        label=gettext_lazy("Wachtwoord"),
        strip=False,
        max_length=128,  # Argon2 krijgt geen megabytes te hashen
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )


class Beheer(AdminSite):
    site_header = gettext_lazy("Beheer hanumanchalisa.nl")
    site_title = gettext_lazy("Beheer")
    index_title = gettext_lazy("Inhoud en gebruikers")

    def has_permission(self, request: HttpRequest) -> bool:
        """Alleen de beheerder, en alleen met tweestapsverificatie (review #55, H2)."""
        return super().has_permission(request) and user_has_device(request.user, confirmed=True)

    def admin_view(self, view: Callable, cacheable: bool = False) -> Any:
        beschermd = super().admin_view(view, cacheable)

        def inner(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
            self._alleen_leraar(request)
            # Een gebonden methode is elke keer een nieuw object; == vergelijkt functie en site.
            verlopen = time.time() - request.session.get(BEVESTIGD, 0) > GELDIG
            if view != self.logout and verlopen:  # pylint: disable=comparison-with-callable
                adres = reverse("beheer:bevestigen", current_app=self.name)
                return redirect(f"{adres}?{urlencode({'next': request.get_full_path()})}")
            return beschermd(request, *args, **kwargs)

        return update_wrapper(inner, view)

    def get_urls(self) -> list[URLResolver | URLPattern]:
        return [path("bevestigen/", self.bevestigen, name="bevestigen"), *super().get_urls()]

    def _alleen_leraar(self, request: HttpRequest) -> None:
        """404 voor ieder ander, ook anoniem: wie BEHEER_PAD kent en geen leraar is, staat in het
        beveiligingslog (SEC-LOG-01)."""
        if not self.has_permission(request):
            log(Soort.TOEGANG_GEWEIGERD)
            raise Http404

    def login(self, request: HttpRequest, extra_context: Any = None) -> HttpResponse:
        self._alleen_leraar(request)
        raise Http404  # inloggen gaat via /inloggen/?next=…

    def logout(self, request: HttpRequest, extra_context: Any = None) -> Any:
        return uitloggen(request)

    def password_change(self, request: HttpRequest, extra_context: Any = None) -> Any:
        return redirect("wachtwoord_vergeten")  # één plek om het wachtwoord te wijzigen

    @method_decorator(sensitive_post_parameters("wachtwoord"))
    @method_decorator(csrf_protect)
    @method_decorator(never_cache)
    def bevestigen(self, request: HttpRequest) -> HttpResponse:
        self._alleen_leraar(request)
        formulier = BevestigFormulier(request.POST or None)
        status = 200
        if request.method == "POST" and formulier.is_valid():
            email, ip = request.user.email, klant_ip(request)  # type: ignore[union-attr]
            if wacht := afremmen.wachttijd(email, ip):
                melding = _("Te veel pogingen. Probeer het over %(n)s seconden opnieuw.")
                formulier.add_error(None, melding % {"n": wacht})
                status = 429
            elif not request.user.check_password(formulier.cleaned_data["wachtwoord"]):
                # Telt mee met de foute inlogpogingen: na 5 een blokkade met mail (SEC-AUT-11).
                afremmen.fout(email, ip)
                formulier.add_error("wachtwoord", _("Dit wachtwoord klopt niet."))
            else:
                afremmen.gelukt(email)
                request.session.cycle_key()  # nieuwe sessie-ID na herauthenticatie (V7.2.4)
                request.session[BEVESTIGD] = time.time()
                return redirect(self._verder(request))
        context = {"formulier": formulier, "next": self._verder(request)}
        return render(request, "kern/beheer_bevestigen.html", context, status=status)

    def _verder(self, request: HttpRequest) -> str:
        volgende = request.POST.get("next") or request.GET.get("next") or ""
        veilig = url_has_allowed_host_and_scheme(
            volgende, {request.get_host()}, request.is_secure()
        )
        return volgende if veilig else reverse("beheer:index", current_app=self.name)


beheer = Beheer(name="beheer")
