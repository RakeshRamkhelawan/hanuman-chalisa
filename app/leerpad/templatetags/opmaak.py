"""De opmaak van de laagteksten (skill/lagen/README.md): alinea's, lijstjes met "- ", *cursief*,
**vet** en ***beide***. Meer niet; daar is geen Markdown-bibliotheek voor nodig."""

import re

from django import template
from django.utils.html import escape
from django.utils.safestring import SafeString, mark_safe

register = template.Library()

_NADRUK = [
    (re.compile(r"\*\*\*(.+?)\*\*\*"), r"<strong><em>\1</em></strong>"),
    (re.compile(r"\*\*(.+?)\*\*"), r"<strong>\1</strong>"),
    (re.compile(r"\*(.+?)\*"), r"<em>\1</em>"),
]


def _regel(tekst: str) -> str:
    tekst = escape(tekst)  # eerst escapen: daarna komen er alleen eigen tags bij
    for patroon, vervanging in _NADRUK:
        tekst = patroon.sub(vervanging, tekst)
    return tekst


@register.filter
def opmaak(tekst: str) -> SafeString:
    blokken = []
    for blok in re.split(r"\n\s*\n", tekst.strip()):
        regels = [r.strip() for r in blok.splitlines() if r.strip()]
        if regels and all(r.startswith("- ") for r in regels):
            blokken.append("<ul>" + "".join(f"<li>{_regel(r[2:])}</li>" for r in regels) + "</ul>")
        elif regels:
            blokken.append(f"<p>{_regel(' '.join(regels))}</p>")
    return mark_safe("".join(blokken))  # noqa: S308  # nosec B308 B703: elke regel is ge-escaped


@register.filter
def nadruk(tekst: str) -> SafeString:
    """Alleen *cursief* en **vet**, zonder alinea: voor een betekenis in de woordenlijst."""
    return mark_safe(_regel(tekst))  # noqa: S308  # nosec B308 B703: ge-escaped in _regel
