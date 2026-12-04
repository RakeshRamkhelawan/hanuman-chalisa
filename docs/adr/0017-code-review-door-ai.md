# 0017. Code-review door een tweede AI-model

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes

## Context

De code wordt geschreven door Claude. Loes is de enige eigenaar en betrokkene; de accounts loes@, rakesh@, shahen@, shiven@ en wiraj@sanskritisetu.org zijn allemaal van haar. Er is dus geen tweede persoon die akkoord geeft of meekijkt. De app verwerkt gevoelige gegevens (reflecties over geloofsbeleving, zie 0008), dus een onafhankelijke blik op inloggen, rechten, verwijderen en de AI-gids is belangrijk.

## Besluit

Vóór livegang, en na grote wijzigingen aan inloggen, rechten of de AI-gids, laat Loes de code nakijken door een tweede AI-model van een andere maker (Gemini of Mistral). Claude levert daarvoor een reviewpakket: de gewijzigde code, de toegangsregels uit de blauwdruk en een vaste lijst reviewvragen. Elke bevinding wordt opgelost of bewust geaccepteerd en vastgelegd. Daarnaast blijven de automatische vangnetten verplicht: toegangstests, Bandit, pip-audit, Gitleaks en een OWASP ZAP-scan (0007, 0011).

## Overwogen alternatieven

- Menselijke reviewer (ontwikkelaar of beveiligingsspecialist): de sterkste controle, maar kost geld of een beschikbaar persoon.
- Geen review: te veel risico bij gevoelige gegevens.
- Review door Claude zelf: geen onafhankelijke blik, want dezelfde maker heeft de code geschreven.

## Gevolgen

Goedkoop en altijd beschikbaar; een model van een andere maker heeft minder dezelfde blinde vlekken. Het blijft een bewust geaccepteerd risico: een AI-review is geen vervanging voor een menselijke beveiligingsreview. Als het aantal studenten groeit of er betalingen bijkomen, wordt een menselijke review opnieuw overwogen in een nieuw ADR.
