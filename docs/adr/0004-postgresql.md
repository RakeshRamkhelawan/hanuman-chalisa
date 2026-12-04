# 0004. PostgreSQL als database

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes (met Rakesh)

## Context

Voortgang, reflecties en gesprekken moeten betrouwbaar bewaard en dagelijks geback-upt worden.

## Besluit

PostgreSQL in een eigen container, met een eigen database en gebruiker, los van Kindstem.

## Overwogen alternatieven

- SQLite: eenvoudiger, maar minder geschikt voor gelijktijdige gebruikers en back-ups tijdens gebruik.
- MySQL/MariaDB: kan ook, maar PostgreSQL is de standaard voor Django.

## Gevolgen

Betrouwbaar en gratis. Back-ups met een dump; herstel wordt elk kwartaal geoefend (0013).
