"""Leraarsoverzicht en studentdetail (FR-LER-01/02/03/07/08, SEC-TOE-02/03, ADR 0035).

Een leraar ziet alleen de eigen studenten; elk ander adres geeft 404. De beheerder ziet iedereen.
Niet-gedeelde reflecties en gidsgesprekken komen hier nergens in (SEC-TOE-03).
"""

from datetime import timedelta
from typing import Any
from uuid import UUID

from django.db.models import Count, Max, OuterRef, QuerySet, Subquery
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts import sessies
from accounts.models import Gebruiker
from begeleiding.forms import (
    BegeleiderFormulier,
    FeedbackStatusFormulier,
    NotitieFormulier,
    OpdrachtFormulier,
    ReactieFormulier,
)
from begeleiding.models import Opdracht, Reactie
from feedback.models import Feedback
from inhoud.models import SOORTEN, Laag, Vers
from kennis.models import Document
from kern.beveiliging import Soort, log
from kern.models import Beveiligingslog
from kern.rechten import eigen_of_404, ingelogd, leraar
from leerpad.models import Voortgang
from leerpad.views import STATIONS
from meldingen.mail import zet_klaar
from oefenen.models import scores_per_station
from reflecties.models import Reflectie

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
    alle_scores = scores_per_station(student)
    stations = []
    for nummer, thema in STATIONS.items():
        in_station = [v for v in verzen if v.station == nummer]
        stations.append(
            {
                "nummer": nummer,
                "thema": thema,
                "afgerond": sum(v.pk in afgerond for v in in_station),
                "totaal": len(in_station),
                "scores": alle_scores.get(nummer),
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
    opdracht: OpdrachtFormulier | None = None,
    reactie: ReactieFormulier | None = None,
) -> HttpResponse:
    # SEC-TOE-03: alleen wat de student zelf deelde.
    gedeeld = student.reflecties.filter(gedeeld=True).select_related("vers")
    context = {
        "student": student,
        "stations": _pad(student),
        "reflecties": [
            (
                reflectie,
                reactie
                if reactie and reactie.instance.reflectie_id == reflectie.pk
                else ReactieFormulier(auto_id=f"r{reflectie.pk}_%s"),
            )
            for reflectie in gedeeld.prefetch_related("reacties__schrijver")
        ],
        "opdrachten": student.opdrachten.select_related("vers", "schrijver"),
        "opdracht": opdracht or OpdrachtFormulier(),
        "notities": student.notities.select_related("schrijver"),
        # FR-GDS-14: alleen datum, aantal en soorten, nooit de vraag.
        "signaleringen": Beveiligingslog.objects.filter(
            gebruiker_id=student.pk, gebeurtenis=Soort.GIDS_GESCHORST
        ).order_by("-aangemaakt"),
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


def _feedback(gebruiker: Gebruiker) -> QuerySet[Feedback]:
    """FR-LER-05: de feedback van de eigen studenten; de beheerder ziet alle feedback."""
    alle = Feedback.objects.select_related("gebruiker", "vers")
    return alle if gebruiker.is_beheerder else alle.filter(gebruiker__begeleider=gebruiker)


def _feedbackpagina(
    request: HttpRequest, fout: FeedbackStatusFormulier | None = None
) -> HttpResponse:
    regels = [
        (
            item,
            fout
            if fout and fout.instance.pk == item.pk
            else FeedbackStatusFormulier(instance=item, auto_id=f"f{item.pk}_%s"),
        )
        for item in _feedback(request.user)  # type: ignore[arg-type]  # leraar
    ]
    nieuw = sum(item.status == Feedback.Status.NIEUW for item, _formulier in regels)
    context = {"regels": regels, "nieuw": nieuw}
    return render(request, "begeleiding/feedback.html", context, status=400 if fout else 200)


@leraar
def feedback(request: HttpRequest) -> HttpResponse:
    return _feedbackpagina(request)


@leraar
@require_POST
def feedback_wijzigen(request: HttpRequest, pk: int) -> HttpResponse:
    """FR-FBK-02: status en notitie worden bewaard."""
    item = get_object_or_404(_feedback(request.user), pk=pk)  # type: ignore[arg-type]  # leraar
    formulier = FeedbackStatusFormulier(request.POST, instance=item, auto_id=f"f{pk}_%s")
    if not formulier.is_valid():
        return _feedbackpagina(request, formulier)
    formulier.save()
    return redirect(reverse("leraar_feedback") + f"#feedback-{pk}")


@leraar
def aanmeldingen(request: HttpRequest) -> HttpResponse:
    """FR-LER-04: nieuwe studenten eerst, met herkomst; blokkeren en deblokkeren."""
    lijst = studenten(request.user).order_by("-aangemaakt")  # type: ignore[arg-type]  # leraar
    return render(request, "begeleiding/aanmeldingen.html", {"studenten": lijst})


@leraar
@require_POST
def blokkeren(request: HttpRequest, kenmerk: UUID) -> HttpResponse:
    """FR-LER-04: de leraar de eigen studenten, de beheerder iedereen; elke keer in het log. Een
    geblokkeerde student kan niet inloggen en raakt elke lopende sessie kwijt: alleen is_active
    zette haar stil, en na deblokkeren was de student dan weer ingelogd (#164)."""
    gekozen = _student(request, kenmerk)
    gekozen.geblokkeerd = not gekozen.geblokkeerd
    gekozen.save(update_fields=["geblokkeerd", "gewijzigd"])
    if gekozen.geblokkeerd:
        sessies.beeindig(gekozen.pk)
    soort = Soort.STUDENT_GEBLOKKEERD if gekozen.geblokkeerd else Soort.STUDENT_GEDEBLOKKEERD
    log(soort, gekozen, door=request.user.pk)
    if request.POST.get("terug") == "student":
        return redirect(reverse("leraar_student", args=[kenmerk]))
    return redirect(reverse("leraar_aanmeldingen") + f"#student-{kenmerk}")


@leraar
@require_POST
def uitloggen(request: HttpRequest, kenmerk: UUID | None = None) -> HttpResponse:
    """ASVS V7.4.5 (#155): de beheerder logt één student, of iedereen behalve zichzelf, uit op
    alle apparaten, zonder te blokkeren. Een leraar krijgt 404, zoals bij `begeleider`."""
    if not request.user.is_beheerder:  # type: ignore[union-attr]  # leraar
        log(Soort.TOEGANG_GEWEIGERD)
        raise Http404
    if kenmerk is None:
        aantal = sessies.beeindig(behalve=request.session.session_key)
        log(Soort.SESSIES_BEEINDIGD, aantal=aantal, via="iedereen")
        return redirect(reverse("leraar_aanmeldingen") + "?uitgelogd")
    gekozen = _student(request, kenmerk)
    aantal = sessies.beeindig(gekozen.pk)
    log(Soort.SESSIES_BEEINDIGD, gekozen, aantal=aantal, door=request.user.pk)
    return redirect(reverse("leraar_student", args=[kenmerk]) + "?uitgelogd#account")


@leraar
def kennis(request: HttpRequest) -> HttpResponse:
    """FR-KEN-07: de kennisbank zoals de laatste import de map zag. Alleen lezen, voor elke leraar:
    de kennisbank hoort bij niemand in het bijzonder."""
    documenten = Document.objects.annotate(blokken_aantal=Count("blokken")).order_by("pad")
    laatste = Document.objects.aggregate(laatste=Max("geimporteerd_op"))["laatste"]
    return render(
        request, "begeleiding/kennis.html", {"documenten": documenten, "laatste": laatste}
    )


@leraar
@require_POST
def opdracht(request: HttpRequest, kenmerk: UUID) -> HttpResponse:
    """FR-OPD-01: de student krijgt een mail zonder de inhoud, met een link (FR-MAIL-03)."""
    gekozen = _student(request, kenmerk)
    formulier = OpdrachtFormulier(request.POST)
    if not formulier.is_valid():
        return _detail(request, gekozen, opdracht=formulier, status=400)
    formulier.instance.student = gekozen
    formulier.instance.schrijver = request.user
    formulier.save()
    link = request.build_absolute_uri(reverse("berichten"))
    zet_klaar(gekozen.email, "nieuwe_opdracht", naam=gekozen.naam, link=link)
    return redirect(reverse("leraar_student", args=[kenmerk]) + "#opdrachten")


@leraar
@require_POST
def reactie(request: HttpRequest, pk: UUID) -> HttpResponse:
    """FR-OPD-03: alleen op een gedeelde reflectie van een eigen student (beheerder: iedereen)."""
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # leraar
    gedeeld = Reflectie.objects.filter(gedeeld=True, gebruiker__rol=Gebruiker.Rol.STUDENT)
    if gebruiker.is_beheerder:
        reflectie = get_object_or_404(gedeeld, pk=pk)
    else:
        reflectie = eigen_of_404(gedeeld, gebruiker, veld="gebruiker__begeleider", pk=pk)
    student = reflectie.gebruiker
    formulier = ReactieFormulier(
        request.POST, instance=Reactie(reflectie=reflectie), auto_id=f"r{pk}_%s"
    )
    if not formulier.is_valid():
        return _detail(request, student, reactie=formulier, status=400)
    formulier.instance.schrijver = gebruiker
    formulier.save()
    link = request.build_absolute_uri(reverse("berichten"))
    zet_klaar(student.email, "reactie_leraar", naam=student.naam, link=link)
    return redirect(reverse("leraar_student", args=[student.kenmerk]) + f"#reflectie-{pk}")


@ingelogd
def berichten(request: HttpRequest) -> HttpResponse:
    """FR-OPD-04: opdrachten en reacties; wat nieuw is, staat gemarkeerd en is daarna gelezen."""
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
    opdrachten = list(gebruiker.opdrachten.select_related("vers", "schrijver"))
    reacties = Reactie.objects.filter(reflectie__gebruiker=gebruiker)
    lijst = list(reacties.select_related("reflectie__vers", "schrijver").order_by("-aangemaakt"))
    nu = timezone.now()
    gebruiker.opdrachten.filter(gelezen_op=None).update(gelezen_op=nu)
    reacties.filter(gelezen_op=None).update(gelezen_op=nu)
    context = {"opdrachten": opdrachten, "reacties": lijst}
    return render(request, "begeleiding/berichten.html", context)


@ingelogd
@require_POST
def afgerond(request: HttpRequest, pk: UUID) -> HttpResponse:
    """FR-OPD-02: afgerond, of toch nog niet; de leraar ziet de status bij de student."""
    gekozen = eigen_of_404(Opdracht.objects.all(), request.user, veld="student", pk=pk)
    gekozen.afgerond_op = None if gekozen.afgerond_op else timezone.now()
    gekozen.save(update_fields=["afgerond_op", "gewijzigd"])
    return redirect(reverse("berichten") + f"#opdracht-{pk}")
