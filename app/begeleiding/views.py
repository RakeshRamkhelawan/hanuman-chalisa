"""Leraarsoverzicht en studentdetail (FR-LER-01/02/03/07/08, SEC-TOE-02/03, ADR 0035).

Een leraar ziet alleen de eigen studenten; elk ander adres geeft 404. De beheerder ziet iedereen.
Niet-gedeelde reflecties en gidsgesprekken komen hier nergens in (SEC-TOE-03).
"""

from datetime import timedelta
from typing import Any
from uuid import UUID

from django.db.models import OuterRef, QuerySet, Subquery
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import Gebruiker
from begeleiding.forms import BegeleiderFormulier, NotitieFormulier
from inhoud.models import SOORTEN, Laag, Vers
from kern.beveiliging import Soort, log
from kern.rechten import eigen_of_404, leraar
from leerpad.models import Voortgang
from leerpad.views import STATIONS
from oefenen.models import scores

STIL_NA = timedelta(days=14)  # FR-LER-01
ACTIEF = timedelta(days=7)


def studenten(gebruiker: Gebruiker) -> QuerySet[Gebruiker]:
    """SEC-TOE-02, FR-LER-08: de eigen studenten; de beheerder ziet ze allemaal."""
    alle = Gebruiker.objects.filter(rol=Gebruiker.Rol.STUDENT)
    return alle if gebruiker.is_beheerder else alle.filter(begeleider=gebruiker)


def _student(request: HttpRequest, kenmerk: UUID) -> Gebruiker:
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # leraar
    if gebruiker.is_beheerder:
        return get_object_or_404(studenten(gebruiker), kenmerk=kenmerk)
    alle = Gebruiker.objects.filter(rol=Gebruiker.Rol.STUDENT)
    return eigen_of_404(alle, gebruiker, veld="begeleider", kenmerk=kenmerk)


@leraar
def overzicht(request: HttpRequest) -> HttpResponse:
    nu = timezone.now()
    laatste = Voortgang.objects.filter(gebruiker=OuterRef("pk")).order_by("-gewijzigd")
    rijen = list(
        studenten(request.user)  # type: ignore[arg-type]  # leraar
        .annotate(station=Subquery(laatste.values("vers__station")[:1]))
        .select_related("begeleider")
        .order_by("naam")
    )
    for rij in rijen:
        rij.stil = rij.laatst_actief < nu - STIL_NA  # type: ignore[attr-defined]
        rij.nieuw = rij.aangemaakt >= nu - ACTIEF  # type: ignore[attr-defined]
    context = {
        "studenten": rijen,
        "actief": sum(s.laatst_actief >= nu - ACTIEF for s in rijen),
        "stil": sum(s.stil for s in rijen),  # type: ignore[attr-defined]
    }
    return render(request, "begeleiding/overzicht.html", context)


def _pad(student: Gebruiker) -> list[dict[str, Any]]:
    """FR-LER-02: per station de afgeronde verzen, de oefenscores en de gelezen lagen per vers."""
    gelezen: dict[int, set[str]] = {}
    for vers_id, soort in student.voortgang.values_list("vers_id", "soort"):
        gelezen.setdefault(vers_id, set()).add(soort)
    afgerond = set(student.afgerond.values_list("vers_id", flat=True))
    namen = dict(Laag.Soort.choices)
    verzen = list(Vers.objects.order_by("volgorde"))
    stations = []
    for nummer, thema in STATIONS.items():
        in_station = [v for v in verzen if v.station == nummer]
        stations.append(
            {
                "nummer": nummer,
                "thema": thema,
                "afgerond": sum(v.pk in afgerond for v in in_station),
                "totaal": len(in_station),
                "scores": scores(student, nummer),
                "verzen": [
                    {
                        "vers": v,
                        "afgerond": v.pk in afgerond,
                        "lagen": [namen[s] for s in SOORTEN if s in gelezen.get(v.pk, ())],
                    }
                    for v in in_station
                    if v.pk in gelezen or v.pk in afgerond
                ],
            }
        )
    return stations


def _detail(
    request: HttpRequest,
    student: Gebruiker,
    notitie: NotitieFormulier | None = None,
    status: int = 200,
) -> HttpResponse:
    context = {
        "student": student,
        "stations": _pad(student),
        # SEC-TOE-03: alleen wat de student zelf deelde.
        "reflecties": student.reflecties.filter(gedeeld=True).select_related("vers"),
        "notities": student.notities.select_related("schrijver"),
        "notitie": notitie or NotitieFormulier(),
        "begeleider": BegeleiderFormulier(initial={"begeleider": student.begeleider_id}),
    }
    return render(request, "begeleiding/student.html", context, status=status)


@leraar
def student(request: HttpRequest, kenmerk: UUID) -> HttpResponse:
    return _detail(request, _student(request, kenmerk))


@leraar
@require_POST
def notitie(request: HttpRequest, kenmerk: UUID) -> HttpResponse:
    """FR-LER-03: met de naam van wie hem schreef."""
    gekozen = _student(request, kenmerk)
    formulier = NotitieFormulier(request.POST)
    if not formulier.is_valid():
        return _detail(request, gekozen, formulier, status=400)
    formulier.instance.student = gekozen
    formulier.instance.schrijver = request.user
    formulier.save()
    return redirect(reverse("leraar_student", args=[kenmerk]) + "#notities")


@leraar
@require_POST
def begeleider(request: HttpRequest, kenmerk: UUID) -> HttpResponse:
    """FR-LER-07: alleen de beheerder koppelt of verplaatst; elke wijziging in het log."""
    if not request.user.is_beheerder:  # type: ignore[union-attr]  # leraar
        log(Soort.TOEGANG_GEWEIGERD)
        raise Http404
    gekozen = _student(request, kenmerk)
    formulier = BegeleiderFormulier(request.POST)
    if formulier.is_valid() and formulier.cleaned_data["begeleider"] != gekozen.begeleider:
        van = gekozen.begeleider_id
        gekozen.begeleider = formulier.cleaned_data["begeleider"]
        gekozen.save(update_fields=["begeleider", "gewijzigd"])
        log(Soort.BEGELEIDER_GEWIJZIGD, gekozen, van=van, naar=gekozen.begeleider_id)
    return redirect(reverse("leraar_student", args=[kenmerk]))
