"""Reciteren: de hele Chalisa, het logboek en het leerschema (FR-REC-01 t/m 03, E7 §6)."""

from datetime import date

from django.db.models import Min, Sum
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from accounts.models import Gebruiker
from inhoud.models import Vers
from kern.rechten import eigen_of_404, ingelogd
from reciteren.forms import LogregelFormulier
from reciteren.models import Logregel

# Het leerschema uit skill/references/recitatie.md, in eigen woorden van Loes; een test houdt
# het gelijk aan dat bestand. Per week: welke verzen, het thema en een tip.
WEKEN = [
    (
        _("D1, D2 en verzen 1–8"),
        _("wie Hanuman is"),
        _("Eerst lezen met de transliteratie, dan meezingen met een opname."),
    ),
    (
        _("verzen 9–20"),
        _("zijn daden"),
        _("Koppel elk vers aan het verhaal — beelden onthouden beter dan klanken."),
    ),
    (_("verzen 21–32"), _("bescherming en genade"), ""),
    (_("verzen 33–40 en de slotdoha"), _("vrucht en overgave"), _("Dan geheel.")),
]
TIPS = [
    _("Elke dag eerst de reeds geleerde verzen herhalen, dan het nieuwe blok."),
    _("Leer per halve regel tot de cesuur; zeg die drie keer, dan de hele regel."),
]


def huidige_week(begin: date | None, vandaag: date) -> int:
    """FR-REC-03: week 1 begint op de dag van de eerste logregel; na week 4 blijft het week 4."""
    if begin is None:
        return 1
    return min(max((vandaag - begin).days // 7, 0), len(WEKEN) - 1) + 1


@ingelogd
def reciteren(request: HttpRequest) -> HttpResponse:
    """Het reciteerscherm met logboek. Een POST met `verwijder` haalt een eigen logregel weg;
    elke andere POST is een nieuwe logregel."""
    gebruiker: Gebruiker = request.user  # type: ignore[assignment]  # ingelogd
    logregels = gebruiker.logregels.all()
    formulier = LogregelFormulier(initial={"datum": timezone.localdate()})
    if request.method == "POST" and "verwijder" in request.POST:
        if not (request.POST["verwijder"].isascii() and request.POST["verwijder"].isdigit()):
            raise Http404
        eigen_of_404(Logregel.objects.all(), gebruiker, pk=request.POST["verwijder"]).delete()
        return redirect("/reciteren/?verwijderd#logboek")
    if request.method == "POST":
        formulier = LogregelFormulier(request.POST, instance=Logregel(gebruiker=gebruiker))
        if formulier.is_valid():
            formulier.save()
            return redirect("/reciteren/?opgeslagen#logboek")
    samen = logregels.aggregate(begin=Min("datum"), totaal=Sum("aantal"))
    week = huidige_week(samen["begin"], timezone.localdate())
    context = {
        "verzen": Vers.objects.order_by("volgorde"),
        "weken": [(nummer, *rest) for nummer, rest in enumerate(WEKEN, start=1)],
        "week": week,
        "tips": TIPS,
        "formulier": formulier,
        "logregels": logregels,
        "totaal": samen["totaal"] or 0,
        "gelukt": next((o for o in ("opgeslagen", "verwijderd") if o in request.GET), None),
    }
    return render(request, "reciteren/reciteren.html", context)
