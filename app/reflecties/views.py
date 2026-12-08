"""Reflecties schrijven, delen en beheren (FR-REF-01/02/03/05, FR-MAIL-03, E7 §6).

Een reflectie van een ander bestaat voor jou niet (404, SEC-TOE-02); ook de leraar komt hier niet
bij andermans reflecties. Gedeelde reflecties leest de eigen leraar bij de student in /leraar/.
"""

from uuid import UUID

from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import Gebruiker
from inhoud.models import Vers
from kern.rechten import eigen_of_404, ingelogd
from meldingen.mail import aan_begeleider
from reflecties.forms import ReflectieFormulier
from reflecties.models import Reflectie


def _eigen(request: HttpRequest, kenmerk: UUID) -> Reflectie:
    return eigen_of_404(Reflectie.objects.select_related("vers"), request.user, pk=kenmerk)


@ingelogd
@require_POST
def opslaan(request: HttpRequest, code: str) -> HttpResponse:
    """Een nieuwe reflectie vanuit de laag Stilte; meerdere per vers mogen."""
    gekozen = get_object_or_404(Vers, code=code)
    formulier = ReflectieFormulier(request.POST)
    if formulier.is_valid():
        formulier.instance.gebruiker = request.user
        formulier.instance.vers = gekozen
        formulier.save()
        adres = reverse("vers_laag", args=[code, "stilte"])
        return redirect(f"{adres}?opgeslagen#reflecties")
    # Alleen bij een leeg of te lang veld; de tekst gaat niet verloren.
    context = {"formulier": formulier, "vers": gekozen, "nieuw": True}
    return render(request, "reflecties/formulier.html", context, status=400)


@ingelogd
def overzicht(request: HttpRequest) -> HttpResponse:
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
    gelukt = next(
        (g for g in ("gewijzigd", "verwijderd", "gedeeld", "prive") if g in request.GET), None
    )
    lijst = gebruiker.reflecties.select_related("vers").prefetch_related("reacties__schrijver")
    context = {"reflecties": lijst, "gelukt": gelukt}
    return render(request, "reflecties/overzicht.html", context)


@ingelogd
def wijzigen(request: HttpRequest, kenmerk: UUID) -> HttpResponse:
    reflectie = _eigen(request, kenmerk)
    formulier = ReflectieFormulier(request.POST or None, instance=reflectie)
    if request.method == "POST" and formulier.is_valid():
        formulier.save()
        return redirect("/reflecties/?gewijzigd")
    context = {"formulier": formulier, "vers": reflectie.vers, "reflectie": reflectie}
    return render(request, "reflecties/formulier.html", context)


@ingelogd
@require_POST
def delen(request: HttpRequest, kenmerk: UUID) -> HttpResponse:
    """Delen aan of uit. Alleen de eerste keer delen gaat er een mail naar de leraar, met de naam
    van de student en een link, nooit de tekst (FR-REF-03, FR-MAIL-03)."""
    reflectie = _eigen(request, kenmerk)
    reflectie.gedeeld = not reflectie.gedeeld
    eerste = reflectie.gedeeld and reflectie.gedeeld_op is None
    if eerste:
        reflectie.gedeeld_op = timezone.now()
    reflectie.save(update_fields=["gedeeld", "gedeeld_op", "gewijzigd"])
    if eerste:
        student: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
        adres = reverse("leraar_student", args=[student.kenmerk]) + "#reflecties"
        link = request.build_absolute_uri(adres)
        aan_begeleider(student, "reflectie_gedeeld", naam=student.naam, link=link)
    return redirect(f"/reflecties/?{'gedeeld' if reflectie.gedeeld else 'prive'}")


@ingelogd
def verwijderen(request: HttpRequest, kenmerk: UUID) -> HttpResponse:
    """Eerst een bevestiging; daarna is de reflectie echt weg uit de database (FR-REF-05)."""
    reflectie = _eigen(request, kenmerk)
    if request.method == "POST":
        reflectie.delete()
        return redirect("/reflecties/?verwijderd")
    return render(request, "reflecties/verwijderen.html", {"reflectie": reflectie})
