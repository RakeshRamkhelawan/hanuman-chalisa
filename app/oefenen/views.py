"""Oefenen per station (FR-OEF-01 t/m 03), de woordenlijst en de leerkaarten (FR-WRD-01/02).

Alles werkt met gewone formulieren: een antwoord gaat met POST, daarna stuurt de view door naar
dezelfde pagina met `?uitleg`, die het laatste antwoord met de uitleg toont.
"""

from django.http import Http404, HttpRequest, HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import get_language

from accounts.models import Gebruiker
from inhoud.models import Oefenvraag, Woord
from kern.rechten import ingelogd
from leerpad.views import STATIONS
from oefenen.models import Leerkaart, Poging, Resultaat, scores


@ingelogd
def oefenen(request: HttpRequest, nummer: int) -> HttpResponse:
    if nummer not in STATIONS:
        raise Http404
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
    vragen = list(Oefenvraag.objects.filter(station=nummer, taal=get_language()))
    poging = gebruiker.pogingen.filter(station=nummer).last()
    open_ = poging if poging and not poging.afgerond else None
    beantwoord = set(open_.resultaten.values_list("oefenvraag_id", flat=True)) if open_ else set()
    vraag = next((v for v in vragen if v.pk not in beantwoord), None) if open_ else None
    context = {"nummer": nummer, "thema": STATIONS[nummer], "totaal": len(vragen)}

    if request.method == "POST":
        if "begin" in request.POST:
            if vragen and vraag is None:  # een onderbroken poging gaat gewoon verder
                Poging.objects.create(gebruiker=gebruiker, station=nummer)
            return redirect("oefenen", nummer=nummer)
        # Een antwoord op een andere vraag dan de volgende (dubbel verstuurd, oude tab): negeren.
        if open_ is None or vraag is None or request.POST.get("vraag") != str(vraag.pk):
            return redirect("oefenen", nummer=nummer)
        gekozen = request.POST.get("gekozen", "")
        if gekozen.isascii() and gekozen.isdigit() and int(gekozen) < len(vraag.opties):
            _, nieuw = Resultaat.objects.get_or_create(
                poging=open_,
                oefenvraag=vraag,
                defaults={
                    "gebruiker": gebruiker,
                    "gekozen": int(gekozen),
                    "goed": int(gekozen) == vraag.juist,
                },
            )
            if nieuw and len(beantwoord) + 1 == len(vragen):
                open_.afgerond = True
                open_.save(update_fields=["afgerond", "gewijzigd"])
            return redirect(reverse("oefenen", args=[nummer]) + "?uitleg")
        context["fout"] = True

    if "uitleg" in request.GET and poging and (laatste := poging.resultaten.last()):
        opties = laatste.oefenvraag.opties
        context |= {
            "resultaat": laatste,
            "vraag": laatste.oefenvraag,
            # Loes kan de opties later inkorten: dan geen fout, maar een leeg antwoord.
            "gekozen": opties[laatste.gekozen] if laatste.gekozen < len(opties) else "",
            "juist": opties[laatste.oefenvraag.juist],
            "klaar": poging.afgerond,
        }
        return render(request, "oefenen/uitleg.html", context)
    if vraag:
        context |= {"vraag": vraag, "volgnummer": len(beantwoord) + 1}
        return render(request, "oefenen/vraag.html", context)
    context["scores"] = scores(gebruiker, nummer)
    return render(request, "oefenen/station.html", context)


@ingelogd
def woordenlijst(request: HttpRequest) -> HttpResponse:
    q = request.GET.get("q", "").strip()
    woorden = Woord.objects.zoek(q) if q else Woord.objects.all()
    return render(request, "oefenen/woordenlijst.html", {"woorden": woorden, "q": q})


@ingelogd
def kaarten(request: HttpRequest) -> HttpResponse:
    """Eén leerkaart tegelijk: eerst de woorden zonder status, dan "nog oefenen" en als laatste
    "ken ik", binnen elke groep het langst niet gezien eerst."""
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
    if request.method == "POST":
        woord_id, status = request.POST.get("woord", ""), request.POST.get("status")
        if not (woord_id.isascii() and woord_id.isdigit()) or status not in Leerkaart.Status.values:
            return HttpResponseBadRequest()
        woord = get_object_or_404(Woord, pk=woord_id)
        Leerkaart.objects.update_or_create(
            gebruiker=gebruiker, woord=woord, defaults={"status": status}
        )
        return redirect("kaarten")
    leerkaarten = {k.woord_id: k for k in gebruiker.leerkaarten.all()}

    def volgorde(woord: Woord) -> tuple:
        kaart = leerkaarten.get(woord.pk)
        if kaart is None:
            return (0,)
        return (1 if kaart.status == Leerkaart.Status.OEFENEN else 2, kaart.gewijzigd)

    woorden = sorted(Woord.objects.all(), key=volgorde)
    eerste = woorden[0] if woorden else None
    context = {
        "woord": eerste,
        "leerkaart": leerkaarten.get(eerste.pk) if eerste else None,
        "totaal": len(woorden),
        "ken_ik": sum(k.status == Leerkaart.Status.KEN_IK for k in leerkaarten.values()),
    }
    return render(request, "oefenen/kaarten.html", context)
