"""Beheerpagina (#166, ADR 0041): de beheerder geeft accounts via een uitnodiging en regelt
studenten en leraren. Alleen de beheerder; voor ieder ander bestaat het adres niet (404).
Een beheerder maken, wijzigen of verwijderen kan hier nooit: die rol blijft op de server
(FR-ACC-10)."""

from uuid import UUID

from django.db import transaction
from django.db.models import Count, QuerySet
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import Gebruiker, Uitnodiging
from accounts.views import _vraag_email_wijziging
from begeleiding.forms import BegeleiderFormulier, GegevensFormulier, UitnodigenFormulier
from kern.beveiliging import Soort, log
from kern.rechten import leraar
from meldingen.mail import aan_beheerder, zet_klaar
from privacy.gegevens import verwijder


def _beheerder(request: HttpRequest) -> Gebruiker:
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # leraar
    if not gebruiker.is_beheerder:
        log(Soort.TOEGANG_GEWEIGERD)
        raise Http404
    return gebruiker


def _accounts() -> QuerySet[Gebruiker]:
    """Wat de beheerder hier regelt: studenten en leraren, nooit een beheerder."""
    return Gebruiker.objects.exclude(rol=Gebruiker.Rol.BEHEERDER)


def _stuur(request: HttpRequest, uitnodiging: Uitnodiging, nieuw: bool) -> None:
    """De mail met de link; bij een nieuwe leraar ook een mail aan de beheerder, zodat een
    leraar die iemand anders via dit account maakte niet ongemerkt blijft (ADR 0041)."""
    link = request.build_absolute_uri(reverse("uitnodiging", args=[uitnodiging.nieuwe_link()]))
    zet_klaar(uitnodiging.email, "uitnodiging", naam=uitnodiging.naam, link=link)
    if nieuw and uitnodiging.rol == Uitnodiging.Rol.LERAAR:
        pagina = request.build_absolute_uri(reverse("leraar_beheer"))
        aan_beheerder("leraar_uitgenodigd", naam=uitnodiging.naam, link=pagina)
    log(Soort.UITNODIGING_VERSTUURD, rol=uitnodiging.rol, opnieuw=not nieuw)


@leraar
def beheer(request: HttpRequest) -> HttpResponse:
    """FR-LER-09: leraren, studenten en openstaande uitnodigingen; iemand uitnodigen."""
    ik = _beheerder(request)
    formulier = UitnodigenFormulier(request.POST or None)
    if request.method == "POST" and formulier.is_valid():
        nieuw = formulier.save(commit=False)
        nieuw.door = ik
        _stuur(request, nieuw, nieuw=True)
        return redirect(reverse("leraar_beheer") + "?uitgenodigd#uitnodigingen")
    context = {
        "formulier": formulier,
        "leraren": Gebruiker.objects.filter(rol=Gebruiker.Rol.LERAAR)
        .annotate(aantal=Count("studenten"))
        .order_by("naam"),
        "studenten": Gebruiker.objects.filter(rol=Gebruiker.Rol.STUDENT)
        .select_related("begeleider")
        .order_by("naam"),
        "uitnodigingen": Uitnodiging.objects.select_related("begeleider").order_by("-aangemaakt"),
        "nu": timezone.now(),
    }
    status = 400 if request.method == "POST" else 200
    return render(request, "begeleiding/beheer.html", context, status=status)


@leraar
@require_POST
def uitnodiging_opnieuw(request: HttpRequest, pk: int) -> HttpResponse:
    """FR-LER-10: een nieuwe link van 7 dagen; de vorige werkt niet meer."""
    _beheerder(request)
    _stuur(request, get_object_or_404(Uitnodiging, pk=pk), nieuw=False)
    return redirect(reverse("leraar_beheer") + "?opnieuw#uitnodigingen")


@leraar
@require_POST
def uitnodiging_intrekken(request: HttpRequest, pk: int) -> HttpResponse:
    _beheerder(request)
    gevonden = get_object_or_404(Uitnodiging, pk=pk)
    log(Soort.UITNODIGING_INGETROKKEN, rol=gevonden.rol)
    gevonden.delete()
    return redirect(reverse("leraar_beheer") + "?ingetrokken#uitnodigingen")


@leraar
def account(request: HttpRequest, kenmerk: UUID) -> HttpResponse:
    """FR-LER-10/11: naam en e-mail wijzigen; een leraar laten stoppen."""
    ik = _beheerder(request)
    gekozen = get_object_or_404(_accounts(), kenmerk=kenmerk)
    gegevens = GegevensFormulier(
        gekozen, initial={"naam": gekozen.naam, "email": gekozen.email}, auto_id="g_%s"
    )
    stoppen = BegeleiderFormulier(request.POST or None, auto_id="s_%s")
    stoppen.fields["begeleider"].queryset = Gebruiker.objects.filter(  # type: ignore[attr-defined]
        rol=Gebruiker.Rol.LERAAR
    ).exclude(pk=gekozen.pk)
    adres = reverse("leraar_beheer_account", args=[kenmerk])
    status = 200
    if request.method == "POST":
        actie, status = request.POST.get("actie"), 400
        if actie == "gegevens":
            gegevens = GegevensFormulier(gekozen, request.POST, auto_id="g_%s")
            if gegevens.is_valid():
                Gebruiker.objects.filter(pk=gekozen.pk).update(
                    naam=gegevens.cleaned_data["naam"], gewijzigd=timezone.now()
                )
                if gegevens.cleaned_data["email"] != gekozen.email:
                    _vraag_email_wijziging(request, gekozen, gegevens.cleaned_data["email"])
                return redirect(adres + "?opgeslagen")
        elif actie == "stoppen" and gekozen.rol == Gebruiker.Rol.LERAAR and stoppen.is_valid():
            nieuw = stoppen.cleaned_data["begeleider"]
            with transaction.atomic():
                aantal = gekozen.studenten.update(begeleider=nieuw)
                # Een andere rol laat elke sessie vervallen (get_session_auth_hash, SEC-SES-02).
                Gebruiker.objects.filter(pk=gekozen.pk).update(
                    rol=Gebruiker.Rol.STUDENT, gewijzigd=timezone.now()
                )
            log(
                Soort.ROL_GEWIJZIGD,
                gekozen,
                van="leraar",
                naar="student",
                door=ik.pk,
                aantal=aantal,
            )
            return redirect(adres + "?gestopt")
    context = {"gekozen": gekozen, "gegevens": gegevens, "stoppen": stoppen}
    return render(request, "begeleiding/beheer_account.html", context, status=status)


@leraar
def verwijderen(request: HttpRequest, kenmerk: UUID) -> HttpResponse:
    """FR-LER-12: eerst een bevestiging; dan het account en alles erop (FR-PRV-02). Studenten van
    een leraar vallen daarna onder de beheerder (begeleider wordt leeg)."""
    _beheerder(request)
    gekozen = get_object_or_404(_accounts(), kenmerk=kenmerk)
    if request.method == "POST":
        verwijder(gekozen, reden="beheerder")
        return redirect(reverse("leraar_beheer") + "?verwijderd")
    context = {"gekozen": gekozen, "aantal": gekozen.studenten.count()}
    return render(request, "begeleiding/beheer_verwijderen.html", context)
