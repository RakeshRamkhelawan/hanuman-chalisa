"""Meta-gegevens en structured data voor publieke pagina's (E9, VND-TEC-04/05/06)."""

from __future__ import annotations

import json
from typing import Any

from django import template
from django.http import HttpRequest
from django.urls import reverse
from django.utils.safestring import SafeString, mark_safe

from kern import seo

register = template.Library()


def _huidige_pagina(request: HttpRequest | None) -> seo.Pagina | None:
    """None als er geen (bruikbaar) verzoek is — bijvoorbeeld op de generieke 500-pagina, die
    Django met een kale Context zonder "request" rendert (#194-regressie: eerst crashte dit)."""
    if request is None:
        return None
    url_naam = getattr(getattr(request, "resolver_match", None), "url_name", None)
    return seo.pagina_voor(url_naam)


@register.inclusion_tag("kern/_seo_meta.html", takes_context=True)
def seo_meta(context: dict[str, Any]) -> dict[str, Any]:
    """VND-TEC-06: unieke meta-description en canonical, alleen op een publieke pagina."""
    pagina = _huidige_pagina(context.get("request"))
    if pagina is None:
        return {"beschrijving": None, "canonical": None}
    request = context["request"]
    return {
        "beschrijving": pagina.beschrijving,
        "canonical": request.build_absolute_uri(reverse(pagina.naam)),
    }


@register.simple_tag(takes_context=True)
def seo_json_ld(context: dict[str, Any]) -> SafeString:
    """VND-TEC-04/05: Organization/WebSite-schema zonder persoonsnaam (getoetst door
    `kern/tests/test_geen_naam.py`), met FAQPage alleen waar de pagina al in
    vraag-antwoordvorm staat (`Pagina.faq`, nu nog bij geen enkele pagina)."""
    pagina = _huidige_pagina(context.get("request"))
    if pagina is None:
        return mark_safe("")  # noqa: S308  # nosec B308 B703: lege string, geen invoer
    request = context["request"]
    site_url = request.build_absolute_uri(reverse("welkom"))
    graaf: list[dict[str, Any]] = [
        {"@type": "Organization", "name": "hanumanchalisa.nl", "url": site_url},
        {"@type": "WebSite", "name": "hanumanchalisa.nl", "url": site_url, "inLanguage": "nl"},
    ]
    if pagina.faq:
        graaf.append(
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": vraag,
                        "acceptedAnswer": {"@type": "Answer", "text": antwoord},
                    }
                    for vraag, antwoord in pagina.faq
                ],
            }
        )
    data = {"@context": "https://schema.org", "@graph": graaf}
    # "</" zou het script-element afsluiten; de CSP blokkeert dit element niet (geen
    # JavaScript-MIME-type, dus geen "script" voor de browser bij het afdwingen van CSP).
    tekst = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return mark_safe(  # noqa: S308  # nosec B308 B703: json.dumps + "</"-escape, geen gebruikersinvoer
        f'<script type="application/ld+json">{tekst}</script>'
    )
