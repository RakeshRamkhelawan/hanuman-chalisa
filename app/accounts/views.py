"""Aanmelden, inloggen, uitloggen, Mijn account en tweestapsverificatie (FR-ACC-01 t/m 08/12,
SEC-AUT, SEC-SES-01 t/m 05). Mijn pad staat in `leerpad.views`."""

import time
from base64 import b32encode
from collections.abc import Callable
from datetime import timedelta

import qrcode
from django import forms
from django.conf import settings
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.db import IntegrityError, transaction
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST
from django_otp import user_has_device
from django_otp.plugins.otp_totp.models import TOTPDevice
from qrcode.image.svg import SvgPathImage

from accounts import afremmen, apparaat, sessies
from accounts.forms import (
    AanmeldFormulier,
    AdresFormulier,
    CodeFormulier,
    EmailWijzigenFormulier,
    InlogFormulier,
    NaamFormulier,
    NieuwWachtwoordFormulier,
    TweestapFormulier,
    UitnodigingFormulier,
    WachtwoordWijzigenFormulier,
)
from accounts.models import BekendApparaat, Gebruiker, Herstelcode, Token, Uitnodiging
from kern.beveiliging import Soort, log
from kern.logboek import klant_ip
from kern.rechten import ingelogd, openbaar
from meldingen.mail import zet_klaar

# FR-ACC-06, SEC-AUT-07: dezelfde melding voor een onbekend adres en een fout wachtwoord.
ONJUIST = gettext_lazy("Dit e-mailadres en wachtwoord horen niet bij elkaar.")
ONJUIST_WACHTWOORD = gettext_lazy("Dit wachtwoord klopt niet.")
# Half ingelogd: wachtwoord goed, code nog niet. Zo lang mag de code duren.
HALF = "half_ingelogd"
HALF_GELDIG = 5 * 60


def _verder(request: HttpRequest) -> str:
    volgende = request.POST.get("next") or request.GET.get("next") or ""
    veilig = url_has_allowed_host_and_scheme(volgende, {request.get_host()}, request.is_secure())
    return volgende if veilig else "pad"


@openbaar
@sensitive_post_parameters("wachtwoord")
@csrf_protect
@never_cache
def aanmelden(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("pad")
    formulier = AanmeldFormulier(request.POST or None)
    status = 200
    if request.method == "POST" and formulier.is_valid():
        gegevens = formulier.cleaned_data
        if not afremmen.aanmelden(klant_ip(request)):
            log(Soort.AANMELDLIMIET)  # ASVS V16.3.3 (#152)
            formulier.add_error(
                None, _("Er zijn vanaf dit adres te veel aanmeldingen. Probeer het over een uur.")
            )
            status = 429
        else:
            if gegevens["website"]:  # een ingevuld lokveld: een bot, geen account (FR-ACC-12)
                log(Soort.LOKVELD)  # ASVS V16.3.3 (#152)
            else:
                _maak_account(request, gegevens)
            # Altijd dezelfde vervolgpagina, ook bij een bestaand adres (FR-ACC-06).
            return redirect("aanmelden_verstuurd")
    return render(request, "accounts/aanmelden.html", {"formulier": formulier}, status=status)


def _maak_account(request: HttpRequest, gegevens: dict) -> None:
    email, nu = gegevens["email"], timezone.now()
    try:
        # Het e-mailadres is uniek: bestaat het al, dan faalt het opslaan. Zo kost een bestaand
        # adres net zoveel tijd (het wachtwoord wordt ook dan gehasht) en verraadt niets het.
        with transaction.atomic():
            gebruiker = Gebruiker.objects.create_user(
                email=email,
                wachtwoord=gegevens["wachtwoord"],
                naam=gegevens["naam"],
                herkomst=gegevens["herkomst"],
                leeftijd_bevestigd=True,
                toestemming_op=nu,
                toestemming_versie=settings.PRIVACY_VERSIE,
            )
            _stuur_bevestiging(request, gebruiker)
    except IntegrityError:
        zet_klaar(email, "al_aangemeld", link=request.build_absolute_uri(reverse("inloggen")))


@openbaar
def aanmelden_verstuurd(request: HttpRequest) -> HttpResponse:
    return render(request, "accounts/aanmelden_verstuurd.html")


def _stuur_bevestiging(request: HttpRequest, gebruiker: Gebruiker) -> None:
    """Een nieuwe link van 24 uur (FR-ACC-03); een oudere, ongebruikte link vervalt."""
    gebruiker.tokens.filter(soort=Token.Soort.BEVESTIGEN, gebruikt_op__isnull=True).delete()
    ruw = Token.maak(gebruiker, Token.Soort.BEVESTIGEN, timedelta(hours=24))
    link = request.build_absolute_uri(reverse("bevestig", args=[ruw]))
    # Geen naam: het adres is nog niet bevestigd, en anders zet een vreemde zijn eigen tekst in
    # een mail van ons aan een willekeurig adres (review #55).
    zet_klaar(gebruiker.email, "bevestigen", link=link)


@openbaar
@csrf_protect
@never_cache
def bevestig(request: HttpRequest, token: str) -> HttpResponse:
    """Openen toont een knop; pas de knop bevestigt (E7: geen wijzigingen via GET). Zo gebruikt
    een mailprogramma dat links vooraf opent de link niet op (SEC-AUT-06)."""
    gevonden = Token.geldig(token, Token.Soort.BEVESTIGEN)
    if request.method == "POST" and gevonden:
        nu = timezone.now()
        with transaction.atomic():
            gevonden.gebruikt_op = nu
            gevonden.save(update_fields=["gebruikt_op", "gewijzigd"])
            Gebruiker.objects.filter(pk=gevonden.gebruiker_id, email_bevestigd__isnull=True).update(
                email_bevestigd=nu, gewijzigd=nu
            )
        return redirect("/inloggen/?bevestigd")
    return render(request, "accounts/bevestig.html", {"geldig": gevonden is not None})


@openbaar
@csrf_protect
@never_cache
def bevestig_opnieuw(request: HttpRequest) -> HttpResponse:
    formulier = AdresFormulier(request.POST or None)
    status = 200
    if request.method == "POST" and formulier.is_valid():
        email = formulier.cleaned_data["email"]
        if not afremmen.per_adres("opnieuw", email, klant_ip(request)):
            formulier.add_error(None, _("Te veel aanvragen. Probeer het over een uur opnieuw."))
            status = 429
        else:
            gebruiker = Gebruiker.objects.filter(
                email=email, email_bevestigd__isnull=True, geblokkeerd=False
            ).first()
            if gebruiker:
                _stuur_bevestiging(request, gebruiker)
            # Dezelfde vervolgpagina, of er nu een onbevestigd account is of niet (FR-ACC-06).
            return redirect("aanmelden_verstuurd")
    return render(
        request, "accounts/bevestig_opnieuw.html", {"formulier": formulier}, status=status
    )


@openbaar
@sensitive_post_parameters("wachtwoord")
@csrf_protect
@never_cache
def inloggen(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("pad")
    formulier = InlogFormulier(request.POST or None)
    status, onbevestigd = 200, False
    if request.method == "POST" and formulier.is_valid():
        email, ip = formulier.cleaned_data["email"], klant_ip(request)
        bekend = BekendApparaat.bekend(email, request.COOKIES.get(apparaat.cookienaam()))
        if wacht := afremmen.wachttijd(email, ip, bekend):
            formulier.add_error(
                None, _("Te veel pogingen. Probeer het over %(n)s seconden opnieuw.") % {"n": wacht}
            )
            status = 429
        elif (
            gebruiker := authenticate(
                request, username=email, password=formulier.cleaned_data["wachtwoord"]
            )
        ) is None:
            afremmen.fout(email, ip)
            formulier.add_error(None, ONJUIST)
        elif not gebruiker.email_bevestigd:
            formulier.add_error(
                None, _("Bevestig eerst je e-mailadres met de link uit de mail die we je stuurden.")
            )
            onbevestigd = True
        elif user_has_device(gebruiker, confirmed=True):
            # Nog niet ingelogd: eerst de code (FR-ACC-08). Alleen dit kenmerk staat in de sessie.
            request.session[HALF] = {
                "id": gebruiker.pk,
                "tot": time.time() + HALF_GELDIG,
                "blijven": formulier.cleaned_data["blijven"],
                "next": _verder(request),
            }
            return redirect("inloggen_code")
        else:
            return _log_in(request, gebruiker, formulier.cleaned_data["blijven"], _verder(request))
    context = {
        "formulier": formulier,
        "uitgelogd": "uitgelogd" in request.GET,
        "bevestigd": "bevestigd" in request.GET,
        "gewijzigd": "gewijzigd" in request.GET,
        "verlopen": "verlopen" in request.GET,
        "onbevestigd": onbevestigd,
        "next": _verder(request),
    }
    return render(request, "accounts/inloggen.html", context, status=status)


def _log_in(request: HttpRequest, gebruiker: Gebruiker, blijven: bool, verder: str) -> HttpResponse:
    afremmen.gelukt(gebruiker.email)
    login(request, gebruiker)  # nieuwe sessie-ID (SEC-SES-02)
    log(Soort.INLOGGEN_GELUKT, gebruiker)
    request.session.update({"ingelogd": time.time(), "actief": time.time(), "blijven": blijven})
    # Voor het overzicht in Mijn account (V7.5.2): alleen browser en systeem.
    request.session["apparaat"] = sessies.apparaat(request.headers.get("User-Agent", ""))
    # Met "ingelogd blijven" een cookie van 14 dagen, anders tot de browser sluit.
    request.session.set_expiry(None if blijven else 0)
    return redirect(verder)


def _code_klopt(gebruiker: Gebruiker, code: str) -> bool:
    """Een code uit de app (elke code één keer, django-otp) of een ongebruikte herstelcode."""
    apparaat = TOTPDevice.objects.filter(user=gebruiker, confirmed=True).first()
    if apparaat and code.isdigit() and apparaat.verify_token(code):
        return True
    return Herstelcode.gebruik(gebruiker, code)


@openbaar
@sensitive_post_parameters("code")
@csrf_protect
@never_cache
def inloggen_code(request: HttpRequest) -> HttpResponse:
    """Tweede stap van inloggen met tweestapsverificatie (FR-ACC-08)."""
    half: dict = request.session.get(HALF) or {}
    gebruiker = Gebruiker.objects.filter(pk=half.get("id", 0), geblokkeerd=False).first()
    if not gebruiker or time.time() > half["tot"]:
        request.session.pop(HALF, None)
        return redirect("/inloggen/?verlopen")
    formulier = CodeFormulier(request.POST or None)
    status = 200
    if request.method == "POST" and formulier.is_valid():
        ip = klant_ip(request)
        if wacht := afremmen.wachttijd(gebruiker.email, ip):
            formulier.add_error(
                None, _("Te veel pogingen. Probeer het over %(n)s seconden opnieuw.") % {"n": wacht}
            )
            status = 429
        elif _code_klopt(gebruiker, formulier.cleaned_data["code"].strip()):
            del request.session[HALF]
            return _log_in(request, gebruiker, half["blijven"], half["next"])
        else:
            afremmen.fout(gebruiker.email, ip, Soort.CODE_FOUT)
            formulier.add_error(None, _("Deze code klopt niet."))
    return render(request, "accounts/inloggen_code.html", {"formulier": formulier}, status=status)


@openbaar
@csrf_protect
@never_cache
def wachtwoord_vergeten(request: HttpRequest) -> HttpResponse:
    formulier = AdresFormulier(request.POST or None)
    status = 200
    if request.method == "POST" and formulier.is_valid():
        email = formulier.cleaned_data["email"]
        if not afremmen.per_adres("herstel", email, klant_ip(request)):
            formulier.add_error(None, _("Te veel aanvragen. Probeer het over een uur opnieuw."))
            status = 429
        else:
            if gebruiker := Gebruiker.objects.filter(email=email, geblokkeerd=False).first():
                _stuur_herstel(request, gebruiker)
            # Dezelfde melding, of er nu een account is of niet (FR-ACC-06).
            return redirect("/wachtwoord/vergeten/?verstuurd")
    context = {"formulier": formulier, "verstuurd": "verstuurd" in request.GET}
    return render(request, "accounts/wachtwoord_vergeten.html", context, status=status)


def _stuur_herstel(request: HttpRequest, gebruiker: Gebruiker) -> None:
    """Een herstellink van 1 uur (FR-ACC-05); een oudere, ongebruikte link vervalt."""
    gebruiker.tokens.filter(soort=Token.Soort.HERSTELLEN, gebruikt_op__isnull=True).delete()
    ruw = Token.maak(gebruiker, Token.Soort.HERSTELLEN, timedelta(hours=1))
    link = request.build_absolute_uri(reverse("wachtwoord_nieuw", args=[ruw]))
    zet_klaar(gebruiker.email, "wachtwoord_herstel", naam=gebruiker.naam, link=link)


@openbaar
@sensitive_post_parameters("wachtwoord")
@csrf_protect
@never_cache
def wachtwoord_nieuw(request: HttpRequest, token: str) -> HttpResponse:
    gevonden = Token.geldig(token, Token.Soort.HERSTELLEN)
    if gevonden is None:
        return render(request, "accounts/wachtwoord_nieuw.html", {"geldig": False})
    gebruiker = gevonden.gebruiker
    formulier = NieuwWachtwoordFormulier(gebruiker, request.POST or None)
    if request.method == "POST" and formulier.is_valid():
        nu = timezone.now()
        with transaction.atomic():
            gevonden.gebruikt_op = nu
            gevonden.save(update_fields=["gebruikt_op", "gewijzigd"])
            # Een ander wachtwoord laat alle sessies vervallen (get_session_auth_hash, SEC-SES-05).
            gebruiker.set_password(formulier.cleaned_data["wachtwoord"])
            # De link kwam aan op dit adres; daarmee is het ook bevestigd.
            gebruiker.email_bevestigd = gebruiker.email_bevestigd or nu
            gebruiker.save()
        afremmen.gelukt(gebruiker.email)  # een blokkade door foute pogingen vervalt
        log(Soort.WACHTWOORD_GEWIJZIGD, gebruiker, via="wachtwoord_vergeten")
        return redirect("/inloggen/?gewijzigd")
    context = {"geldig": True, "formulier": formulier}
    return render(request, "accounts/wachtwoord_nieuw.html", context)


@openbaar
@sensitive_post_parameters("wachtwoord")
@csrf_protect
@never_cache
def uitnodiging(request: HttpRequest, token: str) -> HttpResponse:
    """FR-LER-09, ADR 0041: het account ontstaat pas hier, met het eigen wachtwoord en de eigen
    toestemming. De link kwam aan op dit adres, dus dat is bevestigd. Openen gebruikt de link niet
    op; pas versturen (SEC-AUT-06)."""
    gevonden = Uitnodiging.geldig(token)
    if gevonden is None:
        return render(request, "accounts/uitnodiging.html", {"geldig": False})
    voorlopig = Gebruiker(email=gevonden.email, naam=gevonden.naam, rol=gevonden.rol)
    formulier = UitnodigingFormulier(voorlopig, request.POST or None)
    if request.method == "POST" and formulier.is_valid():
        gegevens, nu = formulier.cleaned_data, timezone.now()
        try:
            with transaction.atomic():
                gebruiker = Gebruiker.objects.create_user(
                    email=gevonden.email,
                    wachtwoord=gegevens["wachtwoord"],
                    naam=gevonden.naam,
                    herkomst=gegevens["herkomst"],
                    leeftijd_bevestigd=True,
                    toestemming_op=nu,
                    toestemming_versie=settings.PRIVACY_VERSIE,
                    email_bevestigd=nu,
                )
                Gebruiker.objects.filter(pk=gebruiker.pk).update(
                    rol=gevonden.rol, begeleider=gevonden.begeleider
                )
                gevonden.delete()
        except IntegrityError:  # intussen zelf aangemeld met dit adres: dat account blijft
            gevonden.delete()
            return redirect("inloggen")
        log(Soort.UITNODIGING_AANVAARD, gebruiker, rol=gevonden.rol)
        return redirect("/inloggen/?bevestigd")
    context = {"geldig": True, "formulier": formulier, "uitnodiging": gevonden}
    return render(request, "accounts/uitnodiging.html", context)


@openbaar
@require_POST
def uitloggen(request: HttpRequest) -> HttpResponse:
    logout(request)  # wist de sessie ook op de server (SEC-SES-05)
    antwoord = redirect("/inloggen/?uitgelogd")
    # Ook de browsercache weg (ASVS V14.3.1, #54); cookies niet: het apparaatcookie blijft.
    antwoord["Clear-Site-Data"] = '"cache", "storage"'
    return antwoord


@sensitive_post_parameters("huidig", "wachtwoord")
@ingelogd
@csrf_protect
@never_cache
def account(request: HttpRequest) -> HttpResponse:
    """Mijn account: naam, wachtwoord en e-mailadres wijzigen (FR-ACC-07, SEC-AUT-08). Drie
    formulieren op één pagina; het verborgen veld `onderdeel` zegt welk er verstuurd is."""
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
    onderdeel = request.POST.get("onderdeel") if request.method == "POST" else None
    gegevens = {
        o: request.POST if onderdeel == o else None for o in ("naam", "wachtwoord", "email")
    }
    naam = NaamFormulier(gegevens["naam"], initial={"naam": gebruiker.naam})
    # Eigen id's per formulier: beide hebben een veld "huidig".
    wachtwoord = WachtwoordWijzigenFormulier(gebruiker, gegevens["wachtwoord"], auto_id="id_ww_%s")
    email = EmailWijzigenFormulier(gegevens["email"], auto_id="id_mail_%s")
    status = 200
    if onderdeel == "naam" and naam.is_valid():
        gebruiker.naam = naam.cleaned_data["naam"]
        gebruiker.save(update_fields=["naam", "gewijzigd"])
        return redirect("/account/?naam")
    if onderdeel == "sessie":
        # V7.5.2 (#155): één ander apparaat, of alle andere; dit apparaat blijft ingelogd.
        gekozen = request.POST.get("sessie", "")
        aantal = sessies.beeindig(
            gebruiker.pk,
            behalve=request.session.session_key,
            alleen="" if gekozen == "andere" else gekozen,
        )
        log(Soort.SESSIES_BEEINDIGD, aantal=aantal, via="mijn_account")
        return redirect("/account/?sessie#sessies")
    if onderdeel in ("wachtwoord", "email"):
        formulier = wachtwoord if onderdeel == "wachtwoord" else email
        if formulier.is_valid() or "huidig" in formulier.cleaned_data:
            status = _toets_huidig(request, formulier)
        if formulier.is_valid() and onderdeel == "wachtwoord":
            _wijzig_wachtwoord(request, gebruiker, formulier.cleaned_data["wachtwoord"])
            return redirect("/account/?wachtwoord")
        if formulier.is_valid():
            nieuw = formulier.cleaned_data["email"]
            if afremmen.per_adres("emailwijzigen", nieuw, klant_ip(request)):
                _vraag_email_wijziging(request, gebruiker, nieuw)
                return redirect("/account/?email")
            formulier.add_error(None, _("Te veel aanvragen. Probeer het over een uur opnieuw."))
            status = 429
    context = {
        "naam": naam,
        "wachtwoord": wachtwoord,
        "email": email,
        "gelukt": next(
            (o for o in ("naam", "wachtwoord", "email", "sessie") if o in request.GET), None
        ),
        "sessies": sessies.overzicht(gebruiker.pk, request.session.session_key),
        # FR-LER-07: de student ziet wie de begeleider is; zonder eigen leraar de beheerder.
        "begeleider": gebruiker.begeleider
        or Gebruiker.objects.filter(rol=Gebruiker.Rol.BEHEERDER).order_by("pk").first(),
    }
    return render(request, "accounts/account.html", context, status=status)


def _toets_huidig(request: HttpRequest, formulier: forms.Form) -> int:
    """Het huidige wachtwoord, afgeremd zoals bij inloggen (SEC-AUT-03/08). Klopt het niet, dan
    krijgt het formulier een fout. Geeft de status van het antwoord."""
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
    email, ip = gebruiker.email, klant_ip(request)
    if wacht := afremmen.wachttijd(email, ip):
        formulier.add_error(
            None, _("Te veel pogingen. Probeer het over %(n)s seconden opnieuw.") % {"n": wacht}
        )
        return 429
    if not gebruiker.check_password(formulier.cleaned_data["huidig"]):
        afremmen.fout(email, ip)
        formulier.add_error("huidig", ONJUIST_WACHTWOORD)
    return 200


def _wijzig_wachtwoord(request: HttpRequest, gebruiker: Gebruiker, nieuw: str) -> None:
    # Een ander wachtwoord laat alle andere sessies vervallen (get_session_auth_hash, SEC-SES-05);
    # deze sessie krijgt de nieuwe hash en blijft ingelogd.
    gebruiker.set_password(nieuw)
    gebruiker.save(update_fields=["password", "gewijzigd"])
    # Een openstaande herstellink vervalt: die kan van vóór de wijziging zijn (review #55).
    gebruiker.tokens.filter(soort=Token.Soort.HERSTELLEN, gebruikt_op__isnull=True).delete()
    update_session_auth_hash(request, gebruiker)
    log(Soort.WACHTWOORD_GEWIJZIGD, gebruiker, via="mijn_account")
    link = request.build_absolute_uri(reverse("wachtwoord_vergeten"))
    zet_klaar(gebruiker.email, "wachtwoord_gewijzigd", naam=gebruiker.naam, link=link)


def _vraag_email_wijziging(request: HttpRequest, gebruiker: Gebruiker, nieuw: str) -> None:
    """Een link van 24 uur naar het nieuwe adres (FR-ACC-07); een oudere, ongebruikte link vervalt.
    Is het adres al van een account, dan krijgt dat adres een mail daarover en geen link; de pagina
    zegt in beide gevallen hetzelfde (FR-ACC-06). Het oude adres hoort het meteen (SEC-AUT-08)."""
    gebruiker.tokens.filter(soort=Token.Soort.EMAIL_WIJZIGEN, gebruikt_op__isnull=True).delete()
    if Gebruiker.objects.filter(email=nieuw).exists():
        zet_klaar(nieuw, "email_in_gebruik", link=request.build_absolute_uri(reverse("inloggen")))
    else:
        ruw = Token.maak(gebruiker, Token.Soort.EMAIL_WIJZIGEN, timedelta(hours=24), nieuw)
        link = request.build_absolute_uri(reverse("email_bevestig", args=[ruw]))
        zet_klaar(nieuw, "email_wijzigen", naam=gebruiker.naam, link=link)
    link = request.build_absolute_uri(reverse("wachtwoord_vergeten"))
    zet_klaar(gebruiker.email, "email_wijziging_gemeld", naam=gebruiker.naam, link=link)


@openbaar
@csrf_protect
@never_cache
def email_bevestig(request: HttpRequest, token: str) -> HttpResponse:
    """Het nieuwe adres wordt pas het inlogadres na de knop op deze pagina (FR-ACC-07), zoals bij
    `bevestig`. Is het adres intussen van een ander account, dan verandert er niets."""
    gevonden = Token.geldig(token, Token.Soort.EMAIL_WIJZIGEN)
    toestand = "geldig" if gevonden else "ongeldig"
    if request.method == "POST" and gevonden:
        nu = timezone.now()
        try:
            with transaction.atomic():
                gevonden.gebruikt_op = nu
                gevonden.save(update_fields=["gebruikt_op", "gewijzigd"])
                gebruiker = gevonden.gebruiker
                gebruiker.email, gebruiker.email_bevestigd = gevonden.nieuw_email, nu
                gebruiker.save(update_fields=["email", "email_bevestigd", "gewijzigd"])
                # Een herstellink naar het oude adres werkt niet meer (review #55).
                herstel = Token.Soort.HERSTELLEN
                gebruiker.tokens.filter(soort=herstel, gebruikt_op__isnull=True).delete()
            # Openbare pagina: de link kan op een ander apparaat geopend zijn, dus het account mee.
            log(Soort.EMAIL_GEWIJZIGD, gebruiker)
            toestand = "gewijzigd"
        except IntegrityError:
            toestand = "bezet"
    return render(request, "accounts/email_bevestig.html", {"toestand": toestand})


def _qr(apparaat: TOTPDevice) -> dict:
    """Alleen het pad van de QR-code; het sjabloon zet het in een eigen <svg> (geen mark_safe)."""
    beeld = qrcode.make(apparaat.config_url, image_factory=SvgPathImage)
    return {"pad": beeld.path.get("d"), "maat": beeld.pixel_size // beeld.box_size}


def _tweestap_bevestigd(
    request: HttpRequest, formulier: TweestapFormulier, code_klopt: Callable[[str], bool]
) -> int | None:
    """None als wachtwoord én code kloppen (ASVS V7.5.1, #152); anders de status, met de fout in
    het formulier. Foute pogingen tellen mee met het afremmen van inloggen (SEC-AUT-03)."""
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
    email, ip = gebruiker.email, klant_ip(request)
    if wacht := afremmen.wachttijd(email, ip):
        melding = _("Te veel pogingen. Probeer het over %(n)s seconden opnieuw.")
        formulier.add_error(None, melding % {"n": wacht})
        return 429
    if not formulier.is_valid():
        return 200
    if not gebruiker.check_password(formulier.cleaned_data["wachtwoord"]):
        afremmen.fout(email, ip)
        formulier.add_error("wachtwoord", ONJUIST_WACHTWOORD)
        return 200
    if not code_klopt(formulier.cleaned_data["code"].strip()):
        afremmen.fout(email, ip, Soort.CODE_FOUT)
        melding = _("Deze code klopt niet. Kijk of de tijd op je telefoon klopt.")
        formulier.add_error("code", melding)
        return 200
    # Een mail naar het adres van het account: zo merkt de eigenaar een overgenomen sessie.
    link = request.build_absolute_uri(reverse("wachtwoord_vergeten"))
    zet_klaar(email, "tweestap_gewijzigd", link=link)
    if formulier.cleaned_data["andere_uitloggen"]:  # V7.4.3 (#155)
        aantal = sessies.beeindig(gebruiker.pk, behalve=request.session.session_key)
        log(Soort.SESSIES_BEEINDIGD, aantal=aantal, via="tweestap")
    return None


@sensitive_post_parameters("code", "wachtwoord")
@ingelogd
@csrf_protect
@never_cache
def tweestap(request: HttpRequest) -> HttpResponse:
    """Tweestapsverificatie aanzetten (FR-ACC-08, SEC-AUT-04): pas na een goede code en het
    wachtwoord staat het aan; dan volgen de herstelcodes, die alleen in dit antwoord staan."""
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
    if user_has_device(gebruiker, confirmed=True):
        context = {"aan": True, "formulier": TweestapFormulier()}
        return render(request, "accounts/tweestap.html", context)
    # Dezelfde sleutel bij opnieuw laden, zodat een al gescande QR-code blijft werken.
    apparaat = TOTPDevice.objects.filter(user=gebruiker, confirmed=False).first()
    apparaat = apparaat or TOTPDevice.objects.create(user=gebruiker, name="app", confirmed=False)
    formulier = TweestapFormulier(request.POST or None)
    status = 200
    if request.method == "POST":
        status = _tweestap_bevestigd(request, formulier, apparaat.verify_token) or 0
        if not status:
            apparaat.confirmed = True
            apparaat.save(update_fields=["confirmed"])
            codes = Herstelcode.maak(gebruiker)
            log(Soort.TWEESTAP_AAN)
            return render(request, "accounts/tweestap.html", {"aan": True, "codes": codes})
    context = {
        "formulier": formulier,
        "qr": _qr(apparaat),
        "otpauth": apparaat.config_url,  # opent de app op dezelfde telefoon (#116)
        "sleutel": b32encode(apparaat.bin_key).decode(),
        "uit": "uit" in request.GET,
    }
    return render(request, "accounts/tweestap.html", context, status=status)


@sensitive_post_parameters("code", "wachtwoord")
@ingelogd
@require_POST
@csrf_protect
def tweestap_uit(request: HttpRequest) -> HttpResponse:
    """Uitzetten kan alleen met het wachtwoord én een code uit de app of een herstelcode;
    apparaat en herstelcodes verdwijnen."""
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
    formulier = TweestapFormulier(request.POST)
    status = _tweestap_bevestigd(request, formulier, lambda code: _code_klopt(gebruiker, code))
    if status is None:
        with transaction.atomic():
            TOTPDevice.objects.filter(user=gebruiker).delete()
            Herstelcode.objects.filter(gebruiker=gebruiker).delete()
        log(Soort.TWEESTAP_UIT)
        return redirect("/account/tweestap/?uit")
    context = {"aan": True, "formulier": formulier}
    return render(request, "accounts/tweestap.html", context, status=status)
