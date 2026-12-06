# 0036. Claude test, Loes geeft akkoord

- **Status:** Geaccepteerd
- **Datum:** 2026-12-06
- **Besloten door:** Loes
- **Vervangt:** het deel "Testen" van ADR 0026

## Context

Tot stap 7 doorliep Loes per pull request de testscenario's op test.hanumanchalisa.nl. Op 6 december 2026 zei zij: "ik wil dat jij alles test".

## Besluit

**Wat Claude test, vóór elke vraag om akkoord:**
- `make check`: alle tests, de browsertests met axe (ook op 320 px) en de scans.
- **Lokaal in de ingebouwde browser:** met testgegevens kijken naar elk nieuw of gewijzigd scherm. Dat gebeurt op telefoonformaat en op een breed scherm, en zonder JavaScript waar dat moet werken.
- **Op test na het uitrollen:**
  - in de container controleren of de app gezond is en de migraties gedraaid zijn;
  - elk nieuw scherm openen met de Django-testclient en een testaccount (e-mailadres op `voorbeeld.test`, ingelogd met `force_login`);
  - de mailwachtrij nakijken;
  - controleren of Kindstem vóór en na het uitrollen werkte.
- **De AI-gids:** de evaluatievragen (P16) gaan met echte aanroepen naar Mistral op test. Claude beoordeelt elk antwoord als goed, matig of fout, met een korte reden, in het evaluatieverslag.
- **Het testverslag** staat in de pull request: wat getest is, met welke uitkomst, en wat niet getest kon worden.

**Wat van Loes blijft:**
- beslissen;
- akkoord geven op de pull request, op basis van het stapverslag en het testverslag;
- accounts bij andere diensten (Mistral, Brevo, Bitwarden);
- geheimen.

Loes mag altijd zelf iets bekijken, maar het is geen voorwaarde meer.

**Grenzen:**
- Claude typt geen wachtwoorden, ook niet het extra wachtwoord van test. Daarom gaan de controles op test via de container, niet via de browser.
- Echte gebruikersgegevens blijven op de server en komen niet in een testverslag.
- Testaccounts op test krijgen een adres op `voorbeeld.test`. Daar wordt geen mail heen verstuurd.

## Overwogen alternatieven

- **Loes test zelf:** dat kost haar tijd die ze liever aan de inhoud besteedt.
- **Claude test in de browser op test, met het extra wachtwoord:** dan zou Claude een wachtwoord moeten typen. Dat doet Claude niet.

## Gevolgen

- **Bijgewerkt:** P01 stap 7 en de definitie van klaar, CLAUDE.md, de blauwdruk, E2, README, het PR-sjabloon en P16.
- **Evaluatie van de gids:** issue #47 wordt de evaluatie door Claude.
- **Het risico:** Claude beoordeelt zijn eigen werk. De tegenwicht zit in de vaste tests, het testverslag dat Loes leest, en het startsein voor live dat bij Loes blijft (ADR 0012).
