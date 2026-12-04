# 0009. Leerinhoud gescheiden van gebruikersgegevens, met de skill als bron

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes (met Rakesh)

## Context

De inhoud (verzen, zes lagen, oefenvragen) wordt doorlopend verbeterd door Loes, ook op basis van reacties van gebruikers. Voortgang mag daarbij niet verloren gaan.

## Besluit

Inhoud staat in eigen tabellen (vers, laag, oefenvraag), los van wat studenten doen. De Hanuman Chalisa-skill in `skill/` is de bron; een importscript laadt die in de database. Loes past daarna teksten aan via het beheerscherm; wijzigingen worden ook terug in de skill gezet.

## Overwogen alternatieven

- Inhoud in de code of de templates: elke tekstwijziging wordt een codewijziging.
- Alleen het beheerscherm, zonder skill: de skill en de app lopen uit elkaar.

## Gevolgen

Tekstverbeteringen zonder programmeur. Afspraak nodig welke bron leidend is bij verschil: de database na de eerste import, met een periodieke export terug naar de skill.
