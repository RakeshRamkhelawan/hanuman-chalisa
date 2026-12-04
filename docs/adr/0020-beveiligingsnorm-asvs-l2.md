# 0020. Beveiligingsnorm: OWASP ASVS 5.0, niveau 2

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes

## Context

De app verwerkt reflecties en vragen die iets kunnen zeggen over iemands geloof. Er is geen menselijke beveiligingsreviewer (ADR 0017), dus de norm moet concreet en controleerbaar zijn.

## Besluit

De app voldoet aan OWASP ASVS 5.0.0 niveau 2. De vertaling naar deze app staat in docs/eisen/E4-beveiliging.md. Vóór livegang wordt elke toepasselijke ASVS-eis afgevinkt in een checklist; eisen die niet van toepassing zijn of bewust anders worden ingevuld, worden met reden vastgelegd.

## Overwogen alternatieven

- ASVS niveau 1: lichter, maar mager voor bijzondere persoonsgegevens.
- ASVS niveau 3: bedoeld voor zeer kritieke systemen; onevenredig zwaar.
- Geen vaste norm: niet controleerbaar.

## Gevolgen

Meer eisen en meer tests, met name rond inloggen, sessies, logging en headers. Geeft Loes een objectieve maatstaf om de AI-review (P05) en de eigen controles aan op te hangen.
