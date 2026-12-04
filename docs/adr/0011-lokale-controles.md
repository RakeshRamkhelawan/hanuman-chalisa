# 0011. Lokale controles in plaats van GitHub Actions

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes (met Rakesh)

## Context

Tests en scans moeten bij elke wijziging draaien. GitHub Actions is voor privé-repositories slechts beperkt gratis, en er lopen meerdere projecten.

## Besluit

Alle controles draaien lokaal met één commando (tests, Bandit, pip-audit, Gitleaks) dat Claude vóór elke push uitvoert. De uitkomst staat in het verslag van de stap. Optioneel een pre-commit-hook voor Gitleaks.

## Overwogen alternatieven

- GitHub Actions: automatisch zichtbaar per tak, maar kosten bij veel gebruik.
- Geen vaste controles: onveilig.

## Gevolgen

Geen kosten. Discipline vereist: een push zonder groene controles is niet toegestaan. Een OWASP ZAP-scan op de testomgeving vóór livegang en na grote wijzigingen.
