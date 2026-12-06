# 0026. Werken met issues, een kanbanbord en iteraties van maximaal 5 dagen

- **Status:** Geaccepteerd; iteratieplanning gewijzigd door [0028](0028-iteraties-kritieke-pad.md)
- **Datum:** 2026-12-04
- **Besloten door:** Loes
- **Vervangt:** 0012

## Context

ADR 0012 legde één tak per bouwstap vast. Een bouwstap omvat echter tien tot twintig taken (stap 3 alleen al negentien issues). Loes wil de bouw volgen op een kanbanbord, in iteraties van maximaal 5 dagen, en per taak kunnen testen en goedkeuren. Sinds het agentharnas (pull request 65) weigert een pre-push-hook elke push naar `main`.

## Besluit

- **Issues zijn de opdrachten.** Elk issue volgt het sjabloon in `.github/ISSUE_TEMPLATE/`: context, taak, eisen, randvoorwaarden, wanneer klaar, wat niet mag veranderen, oplevering. De mijlpalen op GitHub zijn de bouwstappen uit de blauwdruk.
- **Kanbanbord** in GitHub Projects met vijf kolommen: Te doen, Deze iteratie, Bezig, Ter beoordeling, Klaar. In Bezig staan **maximaal 2** issues tegelijk.
- **Iteraties van maximaal 5 dagen.** Claude stelt een selectie voor, Loes kiest. Aan het eind volgt een kort overzicht van wat klaar is, wat doorschuift en de lessen voor het harnas.
- **Per issue een eigen tak en pull request** met stapverslag. Werk komt in `main` alleen via die pull request, samengevoegd met een merge-commit na akkoord van Loes.
- **Testen:** (vervangen door ADR 0036: Claude test, Loes geeft akkoord) Loes test per pull request de scenario's van dat issue. Aan het eind van een bouwstap loopt ze de acceptatiecriteria uit de blauwdruk nog één keer in samenhang na.
- **Blijft uit 0012:** live zetten pas na een uitdrukkelijk startsein van Loes; nooit geheimen in de repository.
- **Toeschrijving:** commits krijgen geen Co-Authored-By-regel. Dat Claude het werk deed, blijkt uit de blauwdruk (Claude bouwt), het stapverslag en het akkoord van Loes in elke samenvoeg-commit.

## Overwogen alternatieven

- **Eén tak per bouwstap houden (0012):** een stap wordt een grote, lange tak met veel tegelijk te testen en terug te draaien.
- **Werken zonder bord, alleen met issuelijsten:** minder overzicht over wat bezig is en wat bij Loes ligt.
- **Langere iteraties (2 weken):** Loes ziet minder vaak resultaat en kan later bijsturen.
- **Geen limiet op werk dat bezig is:** veel half werk tegelijk, en meer pull requests die tegelijk op beoordeling wachten.

## Gevolgen

- P01 en P02 beschrijven de werkwijze per issue.
- De sjablonen staan in `.github/`.
- Loes beoordeelt vaker, maar kleinere stukken.
- Het bord zelf maakt Loes aan (issue #5); daarvoor heeft de GitHub-toegang van Claude de rechten `read:project` en `project` nodig om kaarten te verplaatsen.
