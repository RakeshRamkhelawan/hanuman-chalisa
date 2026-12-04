# E5 — Codekwaliteit

Waar de code aan moet voldoen. Alles wat automatisch te controleren is, zit in `make check` (P03); de rest wordt gecontroleerd in de AI-review (P05).

## KWA — Automatisch gecontroleerd

| Nr | Eis | Hulpmiddel | Norm |
| --- | --- | --- | --- |
| KWA-01 | Eenduidige opmaak | Ruff format | Geen verschillen |
| KWA-02 | Geen bekende foutpatronen, ongebruikte code of onveilige constructies | Ruff (regelsets o.a. pyflakes, bugbear, bandit-regels, django, pathlib, simplify) | Geen meldingen |
| KWA-03 | Typeaanduidingen op alle functies buiten tests | mypy met django-stubs | Geen fouten |
| KWA-04 | Complexiteit per functie beperkt | Ruff (mccabe) | Max. 10 |
| KWA-05 | Functies en bestanden overzichtelijk | Ruff / review | Functie bij voorkeur < 40 regels; bestand < 400 regels |
| KWA-06 | Templates netjes en toegankelijk opgebouwd | djLint | Geen meldingen |
| KWA-07 | Testdekking | pytest-cov | ≥ 80% totaal; 100% voor `kern.rechten`, selectors en services met rechtencontrole |
| KWA-08 | Beveiliging | Bandit | Geen middel/hoog |
| KWA-09 | Bibliotheken zonder bekende lekken | pip-audit | Geen bevindingen |
| KWA-10 | Geen geheimen | Gitleaks | Niets gevonden |
| KWA-11 | Geen ontbrekende migraties; Django-deploycontrole schoon | `makemigrations --check`, `check --deploy` | Schoon |
| KWA-12 | Licenties van bibliotheken toegestaan | pip-licenses | Alleen toegestane licenties |
| KWA-13 | Geen vaste Nederlandse teksten buiten vertaalbestanden | Eigen controle (gettext) | Geen meldingen |
| KWA-14 | Toegankelijkheid per scherm | axe-core in routetests | Geen serious/critical |

## STD — Afspraken (gecontroleerd in review)

| Nr | Afspraak |
| --- | --- |
| STD-01 | Opbouw volgens E2: logica in services, lezen via selectors, dunne views, geen logica in templates |
| STD-02 | Code, namen en docstrings in het Engels; teksten voor gebruikers via `gettext`; documentatie en commits in het Nederlands (ADR 0021) |
| STD-03 | Elke module, service en selector heeft een korte docstring: wat, voor wie, welke rechten |
| STD-04 | Namen beschrijven wat iets is of doet; geen afkortingen behalve gangbare (`id`, `url`) |
| STD-05 | Geen `print`; logging via de logger met de regels uit SEC-LOG |
| STD-06 | Geen stille foutafhandeling (`except: pass`); fouten worden afgehandeld of gelogd |
| STD-07 | Instellingen via omgevingsvariabelen; geen geheimen of omgevingsafhankelijke waarden in code |
| STD-08 | Databasemigraties klein, omkeerbaar waar mogelijk, en eerst toevoegen dan pas verwijderen (P10) |
| STD-09 | Elke nieuwe bibliotheek alleen met reden (NFR-ONH-04) |
| STD-10 | Tests beschrijven gedrag in hun naam en verwijzen naar de eis (zie E6) |
| STD-11 | Geen uitgecommentarieerde code of TODO's zonder nummer in `main` |
| STD-12 | CSS via ontwerptokens; geen vaste kleurcodes buiten het tokenbestand |
| STD-13 | JavaScript: alleen eigen, kleine modules zonder inline code; geen externe bronnen |

## Gereedschap vastgezet

Ruff, mypy + django-stubs, pytest + pytest-django + pytest-cov, djLint, Bandit, pip-audit, Gitleaks, pip-licenses, axe-core (via de routetests): vaste versies in `requirements-dev.txt`, ingesteld in `pyproject.toml`. Wijzigingen in de normen alleen via P06.
