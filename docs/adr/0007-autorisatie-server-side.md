# 0007. Autorisatie server-side, bewezen met toegangstests

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes (met Rakesh)

## Context

Gegevens van studenten (reflecties, gesprekken) zijn persoonlijk. Een scherm verbergen is niet genoeg: een aangepast adres mag geen gegevens van een ander opleveren.

## Besluit

Elke opvraging en wijziging controleert op de server wie het vraagt en of die het object mag zien. Elke toegangsregel uit de blauwdruk heeft een automatische test die bij elke wijziging lokaal draait (0011).

## Overwogen alternatieven

- Alleen knoppen en schermen verbergen: onveilig.
- Rechten alleen in de database (row-level security): krachtig, maar dubbel werk naast Django en lastiger te testen voor dit team.

## Gevolgen

Iets meer code en tests per functie. Lekken tussen studenten worden zo aantoonbaar voorkomen.
