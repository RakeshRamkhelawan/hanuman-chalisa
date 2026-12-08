# P03 — Lokale controles (`make check`)

**Doel:** vóór elke push is aangetoond dat de code werkt en geen bekende lekken of geheimen bevat.
**Eigenaar:** Loes · **Uitvoerder:** Claude · **Hoort bij:** ADR 0007, 0011

## Wat `make check` doet

Eén commando in de hoofdmap van de repository, dat in deze volgorde draait en stopt bij de eerste fout:

| # | Controle | Hulpmiddel | Groen als |
| --- | --- | --- | --- |
| 1 | Opmaak en foutpatronen (KWA-01/02/04) | Ruff format + Ruff | geen meldingen |
| 2 | Typeaanduidingen (KWA-03) | mypy + django-stubs | geen fouten |
| 3 | Templates (KWA-06) | djLint | geen meldingen |
| 4 | Vaste teksten buiten vertaalbestanden (KWA-13) | eigen controle | geen meldingen |
| 5 | Django-configuratie (KWA-11) | `manage.py check --deploy` (met productie-instellingen) | geen waarschuwingen |
| 6 | Ontbrekende databasemigraties (KWA-11) | `manage.py makemigrations --check` | niets ontbreekt |
| 7 | Alle tests, inclusief toegangstests (KWA-14); browsertests met axe-core apart in `make toegankelijkheid` (P17) | pytest, Playwright | 100% geslaagd; axe zonder serious of critical |
| 8 | Testdekking (KWA-07) | pytest-cov | minstens 80%; rechtenlogica 100% |
| 9 | Beveiliging in de code (KWA-08) | Bandit | geen bevindingen van niveau middel of hoog |
| 10 | Bekende lekken in bibliotheken (KWA-09) | pip-audit | geen bekende lekken |
| 11 | Licenties (KWA-12) | pip-licenses | alleen toegestane licenties |
| 12 | Geheimen (KWA-10) | Gitleaks (werkmap + geschiedenis) | niets gevonden |

De normen zelf staan in `docs/eisen/E5-codekwaliteit.md`. Daarnaast maakt `make eisen` het dekkingsoverzicht (E6).

Op geheimen wordt alleen lokaal gescand, met Gitleaks: bij elke commit (hook in `.githooks/pre-commit`) en in `make check`. Op GitHub draait geen scanner; de GitGuardian-app is op 6 december 2026 door Loes van de repository gehaald (#24).

De exacte commando's staan in de `Makefile` (#10); de instellingen van de hulpmiddelen in `pyproject.toml` en `.gitleaks.toml`. Versies van de hulpmiddelen staan vast in `requirements-dev.txt`. De browsertests (marker `browser`) tellen niet mee in de dekking; ze draaien in Chromium, dat je eenmalig installeert met `.venv\Scripts\python -m playwright install chromium`. De 100%-dekking voor rechtenlogica geldt zodra `kern.rechten` bestaat (stap 4).

## Regels

- **Rood = niet pushen.** Geen uitzonderingen.
- Een bevinding die geen echt probleem is, mag alleen worden uitgezet met een regel commentaar waarom, en wordt in het stapverslag genoemd.
- Een lek in een bibliotheek zonder beschikbare oplossing: in het stapverslag melden met inschatting; Loes beslist.
- De uitkomst (samenvatting) staat altijd in het stapverslag (P01).

## Extra: aanvalsscan

Vóór livegang (stap 10), na grote wijzigingen aan inloggen, rechten of de AI-gids, en daarna maandelijks (P13). Bevindingen van niveau middel of hoog worden opgelost vóór livegang.

- **Aanvalsscan lokaal:** `bash deploy/zap/scan.sh` vanuit Git Bash in de hoofdmap. Het script start de app met de productie-instellingen in een eigen dockernetwerk, zonder https en zonder snelheidslimiet (`deploy/zap/instellingen.py`). Daarna laat het OWASP ZAP drie rondes aanvallen: zonder account, als student en als leraar. Uitloggen, account verwijderen, tweestap uitzetten en een student blokkeren slaat het over. Er gaan geen mails weg. Rapporten en een overzicht komen in `zap-uit/`. Kijk ook naar het aantal serverfouten (500): elke 500 is een bevinding. Controleer per ingelogde ronde in `log-<rol>.txt` dat de spider duidelijk meer adressen vindt dan zonder account; vindt hij er evenveel, dan was de ronde niet ingelogd (zo was de leraarssessie eerst verlopen: die vervalt na 30 minuten stilte, en de ronde als student duurt uren).
- **Op test alleen wat veilig is:** headers en https met `curl -sI` en `openssl s_client`, en de cookie-instellingen in de rooktest. De aanvalsscan draait niet op test: die vult formulieren in en zet mails in de wachtrij, en de timer verstuurt ze.

## Optioneel: Gitleaks vóór elke commit

Een pre-commit-hook voert Gitleaks uit bij elke commit, zodat een geheim nooit in de geschiedenis belandt.

## Wijzigingen

| Datum | Wijziging |
| --- | --- |
| 8 december 2026 | Aanvalsscan lokaal met `deploy/zap/scan.sh`; op test alleen headers, https en cookies (#54) |
