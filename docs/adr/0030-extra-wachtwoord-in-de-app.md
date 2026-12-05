# 0030. Extra wachtwoord voor de testomgeving in de app

- **Status:** Geaccepteerd
- **Datum:** 2026-12-05
- **Besloten door:** Loes

## Context

De testomgeving `test.hanumanchalisa.nl` staat achter een extra wachtwoord (blauwdruk, P07 rij 9, #15), zodat alleen Loes en wie zij uitnodigt haar zien. P07 noemt daarvoor Caddy. De app staat achter de gedeelde Caddy van Kindstem (besluit #7). Een wachtwoord in Caddy staat als hash in de Caddyfile van Kindstem, buiten `.env`; volgens de harde grenzen staan geheimen alleen in `.env` op de server (P08). Loes zou die hash bovendien zelf in de Caddyfile van Kindstem moeten plakken.

## Besluit

Het extra wachtwoord zit in de app, als middleware in Django (`kern.middleware.testomgeving_wachtwoord`):

- Alleen actief als `TESTOMGEVING_WACHTWOORD` in `.env` staat; op productie blijft die leeg.
- HTTP Basic: de browser vraagt zelf om het wachtwoord; de gebruikersnaam doet er niet toe. Vergelijken in constante tijd (`hmac.compare_digest`).
- Zonder het goede wachtwoord: 401 met `WWW-Authenticate`, met alle beveiligingsheaders van de app.
- `/gezond` blijft open voor de bewaking (FR-OPN-04).
- Pogingen tellen mee in de snelheidslimiet (ADR 0029).

Dit vervangt "met extra wachtwoord" bij Caddy in P07 rij 9. Het site-blok in Caddy blijft zonder geheimen.

## Overwogen alternatieven

- **`basic_auth` in de gedeelde Caddy:** geen code, maar het geheim staat buiten `.env` in de configuratie van Kindstem, en het is niet met pytest te testen.

## Gevolgen

Ongeveer vijftien regels code met tests. Loes zet het wachtwoord zelf in `.env` (P08) en bewaart het in haar kluis. Een fout in de app kan de testomgeving zonder wachtwoord laten zien als de variabele leeg raakt; de test "zonder variabele geen wachtwoord" maakt dat gedrag zichtbaar, en de controle na elke uitrol (P10-A) kijkt of er 401 komt.
