# 0033. Achtergrondtaken als timers op de server, niet in een cron-container

- **Status:** Geaccepteerd
- **Datum:** 2026-12-05
- **Besloten door:** Loes

## Context

ADR 0019 en E7 §10 noemen een cron-container voor de achtergrondtaken. Bij #18 bestond er nog geen enkele taak voor die container: de back-up en de bewaking draaien al als systemd-timers op de server (ADR 0031, 0032), en de beheercommando's uit E7 §10 komen vanaf stap 4.

## Besluit

- **Geen cron-container.** Elke achtergrondtaak krijgt een systemd-timer op de server, zoals de back-up en de bewaking.
- **Django-taken draaien in de app-container die al loopt:** `docker compose exec -T app python manage.py <taak>`. Dat kost geen extra container, ook niet voor de mailwachtrij die elke minuut draait.
- **Loggen:** systemd legt per run start, einde en uitkomst vast in het journal (`journalctl -u <timer>`); de taak zelf schrijft in het logboek (ADR 0032). Een mislukte taak schrijft een ERROR, en die komt bij de bewaking van het volgende uur terecht. Een vaste manier om per taak start, einde en resultaat in het logboek te zetten, komt met de eerste Django-taak (#21).

## Overwogen alternatieven

- **Cron-container nu bouwen:** een container zonder taken, met een extra image of programma (cron of supercronic) dat onderhoud vraagt.
- **Elke taak met `docker compose run`:** start elke keer een nieuwe container; voor een taak die elke minuut draait, is dat zonde.

## Gevolgen

De planning staat in `deploy/systemd/` en wordt op de server geïnstalleerd (zie `docs/server.md`), niet in `compose.yml`. Een timer draait ook als de app net opnieuw start; `docker compose exec` mislukt dan, en de taak draait bij de volgende keer. Vervangt het deel over de cron-container in ADR 0019.
