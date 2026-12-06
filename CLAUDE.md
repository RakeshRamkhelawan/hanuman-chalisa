# hanumanchalisa.nl

Django-webapp waarin studenten de Hanuman Chalisa leren en de leraar, Loes, hen volgt. Loes is de enige eigenaar: zij beslist, test en geeft akkoord. Alle accounts van sanskritisetu.org zijn van haar. Schrijf documenten, commits en uitleg in het Nederlands. Leg een keuze eerst in gewone woorden uit (wat het begrip is en waarom het nu speelt) voordat je opties geeft; de opties zelf zijn kort, zonder opsomming van details.

## Waar je zoekt

| Wanneer | Lees |
| --- | --- |
| Je begint aan een issue of wijziging | `docs/procedures/P01-werkwijze-per-bouwstap.md`, daarna de index `docs/procedures/README.md` voor de procedure van die handeling. Noem de tak volgens P02 (`bouw/nummer-naam`), niet alleen met het nummer |
| Een issue noemt eisnummers (`FR-`, `SEC-`, `NFR-`) | `docs/eisen/`: E6 zegt hoe een test naar een eis verwijst |
| Je maakt of twijfelt over een technische keuze | `docs/adr/README.md`; een nieuw besluit krijgt een nieuw ADR (P06) |
| Je raakt de server | P07 (inrichten), P10 (uitrollen), `docs/server.md` (wat er draait). Op test draait één tak tegelijk: test Loes een open pull request, rol een andere tak pas uit na haar akkoord en de samenvoeging, en voeg dan `main` in die tak. Stuur een script naar de server via Bash (`ssh … 'bash -s' < bestand`), niet via PowerShell: die zet er een BOM en CRLF in. Geef `docker compose exec` in zo'n script `</dev/null` mee, anders leest het de rest van het script weg. Haal je bestanden terug met `tar`, geef de lokale map dan als `/c/…`: met `$TEMP` (`C:\…`) ziet `tar` de `C:` als een andere computer. Raakt een wijziging SSH of de firewall, zet dan eerst een terugval (`sudo systemd-run --on-active=300 …` die de wijziging ongedaan maakt) en hef die pas op na een controle met een nieuwe verbinding. Handwerk van Loes op de server: één bash-opdracht die zij daar plakt, zonder `ssh` ervoor (meestal is zij al ingelogd) |
| Je bouwt of wijzigt een scherm | `docs/eisen/E8-ontwerpsysteem.md` is de maatstaf (het ontwerpcanvas opent alleen met de login van Loes); bouw op `app/templates/basis.html` en `static/css/tokens.css`, kijk naar `/voorbeeld`. Geen inline scripts, `style=` of `on…=`: de CSP blokkeert ze, ook lokaal. Kleuren alleen als variabele uit `tokens.css`; een test weigert vaste kleurcodes daarbuiten. `make toegankelijkheid` draait axe-core in Chromium. Toont een scherm een melding van Django zelf (formulier, wachtwoordregel), test dan de Nederlandse tekst: Django 5.2 mist er een paar. Elke view, ook een proefview in een test, krijgt een regel uit `kern.rechten` (`openbaar`, `ingelogd` of `leraar`); zonder regel geeft de middleware 404 |
| Je werkt aan leerinhoud of de gids | `skill/` (bron van de inhoud), P15, P16, P18 |
| Je wilt weten wat er gebouwd moet worden en waarom | `docs/blauwdruk.md` |
| Je draait de tests of de app lokaal | `README.md`, "Lokaal draaien". Een server die blijft draaien start je met `Start-Process` en een time-out, niet met `&` in Bash: dan blijft de opdracht hangen. `make` draait onder Windows via cmd: schrijf paden in de Makefile met backslash, en start `make` vanuit PowerShell (vanuit Bash vindt het Python niet en faalt `make deploy` op een lege sleutel). Schrijf bestanden als UTF-8 zonder BOM; `Set-Content` in PowerShell zet er een BOM in, en dan faalt `ast.parse`. Losse Python-opdrachten draai je met `.venv\Scripts\python.exe`: de `python` op het pad heeft geen Django. Laat je twee subagents tegelijk bouwen, geef dan elk een eigen worktree met een koppeling naar `.venv` (`New-Item -ItemType Junction`) en een eigen `DATABASE_URL`; haal die koppeling eerst weg met `cmd /c rmdir` voordat je de worktree opruimt, anders verdwijnt de echte `.venv`. Een lang script schrijf je eerst naar een bestand in de scratchpad: een lange heredoc in Bash breekt op aanhalingstekens. Geef .NET-methodes in PowerShell (`[IO.File]::…`) altijd een volledig pad: een relatief pad gaat uit van de map waar het proces startte, en dat kan buiten je worktree liggen |

De levende blauwdruk is het Claude-document "Blauwdruk hanumanchalisa.nl"; `docs/blauwdruk.md` is een kopie. Pas je de kopie aan, meld dan aan Loes dat het Claude-document dezelfde wijziging nodig heeft.

## Stand van zaken

De issues op GitHub zijn de opdrachten; de mijlpalen zijn de bouwstappen uit de blauwdruk. Begin met `gh issue list --repo RakeshRamkhelawan/hanuman-chalisa` en lees het issue dat je oppakt volledig: daarin staan context, taak, eisen, wanneer klaar en wat niet mag veranderen. Het bord is project 3 ("hanumanchalisa.nl"); project 2 is van Kindstem en raak je niet aan.

## Lessen voor het harnas

Sluit elk stapverslag af met **Lessen voor het harnas**: wat moeizaam ging of misging, met een concrete aanpassing aan `CLAUDE.md`, een skill, een grens in `.claude/settings.json` of een hook. Neem die aanpassing op in dezelfde pull request, zodat Loes haar samen met het werk goedkeurt. Is er geen les, schrijf dan "geen".

## Harde grenzen

- **Kindstem draait op dezelfde server: alleen lezen.** Zijn map, containers, database, webserver en gebruiker blijven zoals ze zijn.
- **Verwijderen of overschrijven** op de server (bestanden, database, containers) gebeurt pas na uitdrukkelijk akkoord van Loes in de chat, en altijd met eerst een database-back-up. Dat geldt ook voor een timer die iets verwijdert: installeren mag, aanzetten pas na haar akkoord, in een eigen vraag.
- **De server is voor de draaiende app.** Ontwikkelen gebeurt in deze repository; op de server wordt alleen uitgerold volgens P10.
- **Geheimen staan alleen in `.env` op de server.** Wachtwoorden, sleutels en tokens komen niet in de repository, in commits of in de chat; Loes zet ze daar zelf neer (P08). Haar kluis is Bitwarden (`vault.bitwarden.eu`, map "hanumanchalisa"); noem die met naam en geef de stappen erin als je haar om een nieuw geheim vraagt. Controleer een geheim dat zij invoert alleen op lengte en vorm (ja/nee), nooit met tekens eruit, ook niet het begin; vergelijk de vorm met een werkend geheim van dezelfde soort, niet met een vorm die je aanneemt. Vraag je om twee waarden die op elkaar lijken (login en sleutel), laat de opdracht dan de vorm van elke waarde controleren voordat hij iets opslaat. Laat zo'n opdracht een bestaande regel met dezelfde naam in `.env` vervangen, niet een tweede regel toevoegen. Geef haar handwerk in hooguit drie korte stappen per bericht.
- **`main` bevat alleen wat Loes heeft goedgekeurd.** Werk op een eigen tak (P02); werk komt in `main` via een pull request na haar akkoord. De hook in `.githooks/pre-push` weigert elke push naar `main`; zet hem in een nieuwe kloon aan met `git config core.hooksPath .githooks`.
- **Testen met testgegevens.** Echte gebruikersgegevens blijven op de server: reflecties kunnen iets zeggen over iemands geloof (AVG). Een wachtwoord in een test maak je per run met `secrets.token_urlsafe`, nooit als vaste tekst: een scanner op geheimen ziet die als gelekt.
- **Versteksten komen uit `skill/references/tekst.md`.** Commentaren van anderen staan er in eigen woorden met bron; beschermde vertalingen worden niet letterlijk overgenomen.
