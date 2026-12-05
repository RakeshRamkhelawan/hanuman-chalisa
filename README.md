# hanuman-chalisa

Een interactieve applicatie om de Hanuman Chalisa op een diepgaande, mystieke
manier te leren — straks te vinden op **hanumanchalisa.nl**.

Studenten maken een eigen account en lopen een leerpad door de 43 verzen
(6 stations, per vers 6 lagen: klank, woord, verhaal, stemmen, binnenkant,
stilte). Hun voortgang en reflecties worden bewaard; de leraar (Loes) volgt
iedereen en stuurt bij met feedback en opdrachten.

## Wat staat waar

| Map / bestand | Inhoud |
| --- | --- |
| `docs/blauwdruk.md` | Kopie van de blauwdruk: scope, rollen, schermen, datamodel, toegangsregels, privacy, techniek, beveiliging, bouwvolgorde, ontwikkelprocedure, stijl, besluiten |
| `docs/adr/` | Architectuurbesluiten (ADR's): per technisch onderwerp het besluit, het waarom en de alternatieven |
| `docs/eisen/` | Eisen E1–E8: functioneel, architectuur backend/frontend, niet-functioneel, beveiliging (ASVS 5.0 niveau 2), codekwaliteit, traceerbaarheid, technische specificatie, ontwerpsysteem |
| `docs/procedures/` | Procedures P01–P17: hoe we bouwen, testen, uitrollen, beheren, privacy en inhoud regelen |
| `CHANGELOG.md` | Wat er per versie veranderd is |
| `skill/` | De Hanuman Chalisa-skill: tekst (Devanagari, transliteratie, Nederlandse vertaling), woordenlijst, commentaren, episodes, recitatie, contemplatie, bronnen. Dit is de bron voor de leerinhoud van de app |
| `app/` | (komt in bouwstap 3) De Django-applicatie |

De levende versie van de blauwdruk is het Claude-document
"Blauwdruk hanumanchalisa.nl". Wijzigingen worden daar gemaakt en hier
bijgewerkt.

## Techniek in het kort

Django + PostgreSQL in Docker, achter Caddy (https), op de OVH-server naast
Kindstem. E-mail via Brevo. Domein bij Strato. Testomgeving op
`test.hanumanchalisa.nl`.

## Lokaal draaien (alleen verzonnen gegevens)

```powershell
py -3.13 -m venv .venv
.venv\Scripts\pip install --require-hashes -r requirements.txt -r requirements-dev.txt
docker run -d --name hanuman-dev-db -e POSTGRES_USER=hanuman -e POSTGRES_PASSWORD=hanuman -e POSTGRES_DB=hanuman -p 127.0.0.1:5432:5432 pgvector/pgvector:pg17
.venv\Scripts\python -m pytest
.venv\Scripts\python app\manage.py createcachetable
.venv\Scripts\python app\manage.py runserver
```

Daarna geeft `http://127.0.0.1:8000/gezond` "ok", en `http://127.0.0.1:8000/voorbeeld` toont het ontwerpsysteem.

Voor de controles (P03) zijn ook GNU make, Gitleaks en de testbrowser Chromium nodig: `winget install ezwinports.make`, `winget install Gitleaks.Gitleaks` en `.venv\Scripts\python -m playwright install chromium`. Daarna:

```powershell
make check
make eisen
```

`make check` draait alle controles en stopt bij de eerste fout. `make eisen` werkt `docs/eisen/dekking.md` bij. De hook in `.githooks/pre-commit` laat Gitleaks bij elke commit meekijken. Gebruik `127.0.0.1` en niet `localhost`: onder Windows kost elke databaseverbinding via `localhost` 5 seconden extra.

## Werkwijze

De volledige werkwijze staat in `docs/procedures/` (begin bij P01). In het kort:

Het werk staat als issues op een kanbanbord en wordt gepland in iteraties van maximaal 5 dagen. Elk issue volgt dezelfde ronde:

1. Opdracht in vaste vorm (het issue): context, taak, eisen, wanneer klaar, wat niet mag veranderen, wat wordt opgeleverd.
2. Bouwen op een eigen tak, met tests erbij.
3. Automatisch controleren: alle tests, Bandit (code), pip-audit (bibliotheken), Gitleaks (geheimen).
4. Uitrollen naar de testomgeving.
5. Pull request met stapverslag; Loes test de handmatige scenario's en geeft akkoord.
6. Samenvoegen via de pull request.
7. Pas daarna naar live.

## Regels

- **Nooit geheimen in deze repository:** geen wachtwoorden, API-sleutels,
  `.env`-bestanden of database-dumps. Die staan alleen op de server.
- **Kindstem niet aanraken:** eigen map, containers, database en gebruiker op de server.
- **Verwijderen of overschrijven** op de server alleen na uitdrukkelijk akkoord van Loes.
- **Iedereen een eigen SSH-sleutel** voor de server; nooit een gedeeld wachtwoord.
- **Persoonsgegevens:** reflecties kunnen iets zeggen over iemands geloof
  (bijzondere persoonsgegevens, AVG). Gebruik nooit echte gebruikersgegevens
  om te testen of te debuggen buiten de server.

## Rechten op de inhoud

De oorspronkelijke tekst van de Hanuman Chalisa is eeuwenoud en vrij. De
Nederlandse vertaling in `skill/references/tekst.md` is een eigen
werkvertaling. Commentaren van anderen zijn in eigen woorden samengevat met
bronvermelding; neem geen beschermde vertalingen of commentaren letterlijk over.
