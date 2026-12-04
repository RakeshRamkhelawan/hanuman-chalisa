# 0001. Werken met ADR's

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes

## Context

Besluiten over hanumanchalisa.nl stonden alleen als uitkomst in de blauwdruk. Het waarom en de afgewogen alternatieven ontbraken. Loes zelf over een jaar, de AI-reviewer (0017) en wie later iets wil veranderen hebben dat nodig.

## Besluit

Elk architectuur- of techniekbesluit krijgt een ADR in `docs/adr/`, genummerd en met vaste opbouw: context, besluit, alternatieven, gevolgen, status. Niet-technische keuzes (donatie, leeftijd, kanalen) blijven in de tabel Besluiten van de blauwdruk. Een besluit wordt nooit weggegooid: bij een wijziging komt er een nieuw ADR dat het oude vervangt (status: Vervangen door 00xx).

## Overwogen alternatieven

- Alleen de blauwdruk bijhouden: het waarom raakt kwijt.
- Een wiki buiten de repository: raakt los van de code.

## Gevolgen

Kleine extra moeite per besluit. Daar staat tegenover dat discussies niet opnieuw gevoerd worden en dat een reviewer de keuzes kan nagaan.
