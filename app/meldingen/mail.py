"""Mails in de wachtrij zetten (E7 §7, FR-MAIL-01/02/03). Versturen doet `manage.py verstuur_mail`.

Elke mail heeft een onderwerp hier en twee sjablonen: `mail/<sjabloon>.txt` (platte tekst) en
`mail/<sjabloon>.html` (eenvoudige HTML in de huisstijl).
"""

import functools
import re
from pathlib import Path

from django.conf import settings
from django.template.loader import render_to_string
from django.utils.translation import gettext_lazy as _

from accounts.models import Gebruiker
from meldingen.models import Uitgaand

ONDERWERPEN = {
    "proef": _("Proefmail van hanumanchalisa.nl"),
    "leraar_geblokkeerd": _("Leraarsaccount tijdelijk geblokkeerd"),
    "bevestigen": _("Bevestig je e-mailadres"),
    "al_aangemeld": _("Je hebt al een account"),
    "wachtwoord_herstel": _("Een nieuw wachtwoord kiezen"),
    "nieuw_apparaat": _("Ingelogd op het leraarsaccount vanaf een nieuw apparaat"),
    "wachtwoord_gewijzigd": _("Je wachtwoord is gewijzigd"),
    "tweestap_gewijzigd": _("Je tweestapsverificatie is gewijzigd"),
    "email_wijzigen": _("Bevestig je nieuwe e-mailadres"),
    "email_in_gebruik": _("Er is al een account met dit e-mailadres"),
    "email_wijziging_gemeld": _("Je e-mailadres wordt gewijzigd"),
    "reflectie_gedeeld": _("Een student heeft een reflectie met je gedeeld"),
    "nieuwe_feedback": _("Nieuwe feedback van een student"),
    "gids_signalering": _("De gids is tijdelijk uitgeschakeld voor een student"),
    "nieuwe_opdracht": _("Je hebt een opdracht van je leraar"),
    "reactie_leraar": _("Je leraar heeft gereageerd op je reflectie"),
    "inactief_waarschuwing": _("Je account wordt over een maand verwijderd"),
    "uitnodiging": _("Je bent uitgenodigd voor hanumanchalisa.nl"),
    "leraar_uitgenodigd": _("Er is een nieuwe leraar uitgenodigd"),
}
# FR-MAIL-03: alleen deze velden mogen in een mail, nooit de tekst van een reflectie, gesprek of
# feedback. Een nieuw veld hier is een bewuste keuze, met een test.
VELDEN = {"naam", "link", "tijd", "apparaat", "aantal", "soorten", "tot"}


@functools.cache
def kleuren() -> dict[str, str]:
    """De kleuren uit tokens.css (STD-12), voor de stijl in de HTML-mail."""
    css = (Path(settings.BASE_DIR) / "static" / "css" / "tokens.css").read_text(encoding="utf-8")
    paren = re.findall(r"--kleur-([a-z-]+):\s*(#[0-9A-Fa-f]{6})", css)
    return {naam.replace("-", "_"): waarde for naam, waarde in paren}


def zet_klaar(aan: str, sjabloon: str, **velden: str) -> Uitgaand:
    """Zet een mail in de wachtrij; binnen een minuut verstuurt de timer hem."""
    if onbekend := set(velden) - VELDEN:
        raise ValueError("niet toegestaan in een mail (FR-MAIL-03): " + ", ".join(sorted(onbekend)))
    context = {**velden, "kleur": kleuren()}
    return Uitgaand.objects.create(
        aan=aan,
        sjabloon=sjabloon,
        onderwerp=str(ONDERWERPEN[sjabloon]),
        tekst=render_to_string(f"mail/{sjabloon}.txt", context).strip() + "\n",
        html=render_to_string(f"mail/{sjabloon}.html", context),
    )


def aan_beheerder(sjabloon: str, **velden: str) -> None:
    """Een mail aan elke beheerder (Loes)."""
    beheerders = Gebruiker.objects.filter(rol=Gebruiker.Rol.BEHEERDER)
    for email in beheerders.values_list("email", flat=True):
        zet_klaar(email, sjabloon, **velden)


def aan_begeleider_en_beheerder(student: Gebruiker, sjabloon: str, **velden: str) -> None:
    """Nieuwe feedback en een signalering van de gids (ADR 0035): de eigen begeleider en de
    beheerder, ieder één keer."""
    aan_beheerder(sjabloon, **velden)
    if student.begeleider and student.begeleider.rol == Gebruiker.Rol.LERAAR:
        zet_klaar(student.begeleider.email, sjabloon, **velden)


def aan_begeleider(student: Gebruiker, sjabloon: str, **velden: str) -> None:
    """Een mail aan de eigen begeleider van de student; zonder begeleider de beheerder."""
    if student.begeleider:
        zet_klaar(student.begeleider.email, sjabloon, **velden)
    else:
        aan_beheerder(sjabloon, **velden)
