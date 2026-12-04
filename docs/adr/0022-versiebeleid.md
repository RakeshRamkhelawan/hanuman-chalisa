# 0022. Versies van Python, Django en PostgreSQL

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes

## Context

Beveiligingsupdates moeten jarenlang beschikbaar zijn, met zo min mogelijk grote upgrades. Django 5.2 is de huidige versie met lange ondersteuning; Django 6.2 LTS verschijnt naar verwachting in april 2027.

## Besluit

Python 3.13, Django 5.2 LTS, PostgreSQL 17, in vaste versies (requirements.txt met hashes, vaste Docker-images). Patchversies maandelijks bijwerken (P13). Overstap naar Django 6.2 LTS gepland binnen een half jaar na de release, als eigen bouwstap met volledige tests.

## Overwogen alternatieven

- Django 6.1: nieuwer, maar kortere ondersteuning.
- Steeds de nieuwste versie: meer upgrades, meer kans op problemen.

## Gevolgen

Stabiele basis met lange beveiligingsondersteuning. Eén geplande grote upgrade in 2027.
