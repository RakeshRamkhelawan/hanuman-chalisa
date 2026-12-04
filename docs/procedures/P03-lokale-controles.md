# P03 — Lokale controles (`make check`)

**Doel:** vóór elke push is aangetoond dat de code werkt en geen bekende lekken of geheimen bevat.
**Eigenaar:** Loes · **Uitvoerder:** Claude · **Hoort bij:** ADR 0007, 0011

## Wat `make check` doet

Eén commando in de hoofdmap van de repository, dat in deze volgorde draait en stopt bij de eerste fout:

| # | Controle | Hulpmiddel | Groen als |
| --- | --- | --- | --- |
| 1 | Codestijl en eenvoudige fouten | Ruff | geen meldingen |
| 2 | Django-configuratie | `manage.py check --deploy` (met productie-instellingen) | geen waarschuwingen |
| 3 | Ontbrekende databasemigraties | `manage.py makemigrations --check` | niets ontbreekt |
| 4 | Alle tests, inclusief toegangstests | pytest | 100% geslaagd |
| 5 | Testdekking | pytest-cov | minstens 80% van de code; toegangsregels 100% |
| 6 | Beveiliging in de code | Bandit | geen bevindingen van niveau middel of hoog |
| 7 | Bekende lekken in bibliotheken | pip-audit | geen bekende lekken |
| 8 | Geheimen | Gitleaks (werkmap + geschiedenis) | niets gevonden |

De exacte commando's komen in de `Makefile` (bouwstap 3). Versies van de hulpmiddelen staan vast in `requirements-dev.txt`.

## Regels

- **Rood = niet pushen.** Geen uitzonderingen.
- Een bevinding die geen echt probleem is, mag alleen worden uitgezet met een regel commentaar waarom, en wordt in het stapverslag genoemd.
- Een lek in een bibliotheek zonder beschikbare oplossing: in het stapverslag melden met inschatting; Loes beslist.
- De uitkomst (samenvatting) staat altijd in het stapverslag (P01).

## Extra: aanvalsscan

Vóór livegang (stap 10) en na grote wijzigingen aan inloggen, rechten of de AI-gids: een OWASP ZAP-basisscan tegen test.hanumanchalisa.nl. Bevindingen van niveau middel of hoog worden opgelost vóór livegang.

## Optioneel: Gitleaks vóór elke commit

Een pre-commit-hook voert Gitleaks uit bij elke commit, zodat een geheim nooit in de geschiedenis belandt.
