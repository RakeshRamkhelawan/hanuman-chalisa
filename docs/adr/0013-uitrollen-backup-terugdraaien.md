# 0013. Uitrollen, back-ups en terugdraaien

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes (met Rakesh)

## Context

Een fout bij een nieuwe versie mag niet leiden tot verlies van voortgang of reflecties.

## Besluit

Elke live-versie krijgt een versienummer. Uitrollen: eerst database-back-up, dan nieuwe versie starten, databasewijzigingen doorvoeren en controleren. Terugdraaien: vorige versie starten en zo nodig de back-up terugzetten. Dagelijkse versleutelde back-up naar aparte opslag in de EU, 30 dagen bewaard; herstel elk kwartaal oefenen.

## Overwogen alternatieven

- Geen vaste procedure: risico op dataverlies.
- Back-ups alleen op dezelfde server: verloren bij uitval van de server.

## Gevolgen

Kleine extra kosten voor aparte opslag. Elke uitrol duurt een paar minuten langer.
