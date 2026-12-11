"""Mijn pad, stations en het versscherm (FR-PAD-01/02/04/05, FR-VRS-01 t/m 07, E7 §6)."""

import re
import unicodedata
from datetime import datetime

from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template import TemplateDoesNotExist
from django.template.loader import get_template
from django.utils import timezone
from django.utils.cache import patch_vary_headers
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST
from django_otp import user_has_device

from accounts.models import Gebruiker
from begeleiding.models import ongelezen
from inhoud.models import SOORTEN, Laag, Oefenvraag, Vers, Woord
from kern.rechten import ingelogd
from leerpad.models import VersAfgerond, Voortgang
from oefenen.models import scores
from reflecties.forms import ReflectieFormulier

# ADR 0034; welke verzen in een station staan, staat bij het vers zelf (Vers.station).
STATIONS = {
    1: _("De spiegel poetsen; wie Hanuman is"),
    2: _("Zijn aard: deugd, dienst, klein en groot"),
    3: _("Het levenskruid en Rama's omhelzing"),
    4: _("Wat hij deed: Sugriva, de zon, de ring, de oceaan"),
    5: _("De wachter: bescherming en de Naam"),
    6: _("De gaven en het wonen in het hart"),
}


def laatst_geopend(gebruiker: Gebruiker) -> Vers | None:
    voortgang = gebruiker.voortgang.select_related("vers").order_by("-gewijzigd").first()
    return voortgang.vers if voortgang else None


def vers_van_de_dag(moment: datetime | None = None) -> Vers | None:
    """FR-PAD-04: voor iedereen hetzelfde, elke dag het volgende vers. De datum is die in
    Nederland (TIME_ZONE), dus het wisselt om middernacht Nederlandse tijd."""
    verzen = Vers.objects.order_by("volgorde")
    aantal = verzen.count()
    return verzen[timezone.localdate(moment).toordinal() % aantal] if aantal else None


def _afgerond(gebruiker: Gebruiker) -> set[int]:
    return set(gebruiker.afgerond.values_list("vers_id", flat=True))


@ingelogd
def pad(request: HttpRequest) -> HttpResponse:
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
    laatst = laatst_geopend(gebruiker)
    huidig = laatst.station if laatst else 1
    afgerond = _afgerond(gebruiker)
    verzen = list(Vers.objects.values_list("pk", "station"))
    stations = []
    for nummer, thema in STATIONS.items():
        ids = {pk for pk, station in verzen if station == nummer}
        klaar = len(ids & afgerond)
        stations.append(
            {
                "nummer": nummer,
                "thema": thema,
                "klaar": klaar,
                "totaal": len(ids),
                "afgerond": bool(ids) and klaar == len(ids),
                "huidig": nummer == huidig,
            }
        )
    leraar = gebruiker.is_leraar
    context = {
        "stations": stations,
        "verder": laatst or Vers.objects.first(),
        "van_de_dag": vers_van_de_dag(),
        # FR-ACC-09: zolang tweestapsverificatie uit staat, bij elke inlog een herinnering.
        "herinnering": leraar and not user_has_device(gebruiker, confirmed=True),
        # FR-OPD-01/04: open opdrachten van de leraar en de teller voor Berichten.
        "opdrachten": gebruiker.opdrachten.filter(afgerond_op=None).select_related("vers"),
        "ongelezen": ongelezen(gebruiker),
    }
    return render(request, "leerpad/pad.html", context)


@ingelogd
def station(request: HttpRequest, nummer: int) -> HttpResponse:
    if nummer not in STATIONS:
        raise Http404
    afgerond = _afgerond(request.user)  # type: ignore[arg-type]  # ingelogd
    verzen = [(vers, vers.pk in afgerond) for vers in Vers.objects.filter(station=nummer)]
    context = {
        "nummer": nummer,
        "thema": STATIONS[nummer],
        "verzen": verzen,
        "oefenvragen": Oefenvraag.objects.filter(station=nummer, taal=get_language()).exists(),
        "scores": scores(request.user, nummer),
    }
    return render(request, "leerpad/station.html", context)


def _sleutel(vorm: str) -> str:
    return re.sub(r"[-\s]", "", unicodedata.normalize("NFC", vorm).lower())


def woordstukken(vers: Vers) -> tuple[list[tuple[str, Woord | None]], list[Woord]]:
    """FR-VRS-04: de transliteratie in stukken; een stuk dat een woord uit de woordenlijst van
    dit vers is, krijgt dat woord mee. "Bala, budhi, bidyā" zijn drie vormen van één regel."""
    woorden = list(Woord.objects.filter(verzen__contains=[vers.code]))
    vormen = {
        unicodedata.normalize("NFC", vorm.strip()): woord
        for woord in woorden
        for vorm in re.split(r"[,/]", woord.woord)
        if vorm.strip()
    }
    tekst = unicodedata.normalize("NFC", vers.transliteratie)
    if not vormen:
        return [(tekst, None)], woorden
    per_sleutel = {_sleutel(vorm): woord for vorm, woord in vormen.items()}
    # Een streepje in de woordenlijst mag in het vers een spatie zijn of ontbreken: "pavana-kumāra".
    alternatieven = [
        re.escape(vorm).replace(r"\-", r"[-\s]?") for vorm in sorted(vormen, key=len, reverse=True)
    ]
    patroon = re.compile(rf"(?<!\w)(?:{'|'.join(alternatieven)})(?!\w)", re.IGNORECASE)
    stukken: list[tuple[str, Woord | None]] = []
    begin = 0
    for treffer in patroon.finditer(tekst):
        stukken += [
            (tekst[begin : treffer.start()], None),
            (treffer[0], per_sleutel[_sleutel(treffer[0])]),
        ]
        begin = treffer.end()
    stukken.append((tekst[begin:], None))
    return stukken, woorden


@ingelogd
def vers(request: HttpRequest, code: str, soort: str | None = None) -> HttpResponse:
    """Het versscherm. Een laag openen slaat hem op als gelezen (FR-VRS-03); zonder laag in het
    adres opent de eerste die nog niet gelezen is. De inhoud komt elke keer vers uit de database,
    zodat een wijziging in het beheerscherm meteen zichtbaar is (#37)."""
    if soort is not None and soort not in SOORTEN:
        raise Http404
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
    gekozen = get_object_or_404(Vers, code=code)
    gelezen = set(gebruiker.voortgang.filter(vers=gekozen).values_list("soort", flat=True))
    soort = soort or next((s for s in SOORTEN if s not in gelezen), SOORTEN[0])
    # Opnieuw opslaan zet `gewijzigd`: zo weet Mijn pad welk vers het laatst open was.
    Voortgang.objects.update_or_create(gebruiker=gebruiker, vers=gekozen, soort=soort)
    gelezen.add(soort)
    lagen = {laag.soort: laag for laag in gekozen.lagen.filter(taal=get_language())}
    stukken, woorden = woordstukken(gekozen) if soort == Laag.Soort.WOORD else ([], [])
    try:  # #183: tekening van de innerlijke betekenis; een vers zonder tekening toont er geen
        beeld = get_template(f"leerpad/beelden/{gekozen.code}.html")
    except TemplateDoesNotExist:
        beeld = None
    context: dict[str, object] = {
        "vers": gekozen,
        "beeld": beeld,
        "chips": [(s, Laag.Soort(s).label, s in gelezen) for s in SOORTEN],
        "soort": soort,
        "titel": Laag.Soort(soort).label,
        "laag": lagen.get(soort),
        "stukken": stukken,
        "woorden": woorden,
        "afgerond": gebruiker.afgerond.filter(vers=gekozen).exists(),
        "vorige": Vers.objects.filter(volgorde__lt=gekozen.volgorde).order_by("volgorde").last(),
        "volgende": Vers.objects.filter(volgorde__gt=gekozen.volgorde).order_by("volgorde").first(),
    }
    if soort == Laag.Soort.STILTE:  # FR-REF-01: in de laag Stilte schrijf je een reflectie
        context["reflecties"] = gebruiker.reflecties.filter(vers=gekozen)
        context["reflectieformulier"] = ReflectieFormulier()
    # Een chip via HTMX krijgt alleen het laagvak; terug in de geschiedenis de hele pagina.
    deel = request.headers.get("HX-Request") == "true" and not request.headers.get(
        "HX-History-Restore-Request"
    )
    antwoord = render(request, "leerpad/_laagvak.html" if deel else "leerpad/vers.html", context)
    patch_vary_headers(antwoord, ["HX-Request"])
    return antwoord


@ingelogd
@require_POST
def afronden(request: HttpRequest, code: str) -> HttpResponse:
    """Vers afgerond markeren; nog eens drukken maakt het ongedaan (FR-VRS-03)."""
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
    gekozen = get_object_or_404(Vers, code=code)
    weg, _ = gebruiker.afgerond.filter(vers=gekozen).delete()
    if not weg:
        VersAfgerond.objects.get_or_create(gebruiker=gebruiker, vers=gekozen)
    soort = request.POST.get("laag")
    if soort in SOORTEN:
        return redirect("vers_laag", code=code, soort=soort)
    return redirect("vers", code=code)
