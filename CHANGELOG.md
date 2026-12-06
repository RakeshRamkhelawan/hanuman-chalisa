# Changelog

Wat er per versie van hanumanchalisa.nl is veranderd, in gewone taal. Nieuwste bovenaan. Zie P02 voor de versieregels.

## Nog niet uitgebracht

- Documentatie vooraf: blauwdruk, ADR's 0001–0017 en procedures P01–P17, goedgekeurd door Loes op 4 december 2026.
- Eisen E1–E6 en ADR's 0018–0023 (frontend, backend-opbouw, beveiligingsnorm, taal, versies, tweestapsverificatie), goedgekeurd door Loes op 4 december 2026.
- Ontwerp richting A · Tempelboekje goedgekeurd (ADR 0024, E8 ontwerpsysteem); technische specificatie E7.
- Bescherming tegen aanvallen en misbruik van de gids (ADR 0025).
- E7, E8 en ADR 0024–0025 goedgekeurd door Loes op 4 december 2026.
- Kennisbank voor de gids met zoeken op betekenis (ADR 0027, P18).
- Agentharnas: `CLAUDE.md`, grenzen voor Claude, plugins per project en een hook die elke push naar `main` weigert; goedgekeurd door Loes op 4 december 2026.
- Werken met issues, een kanbanbord en iteraties van maximaal 5 dagen; per issue een tak en pull request (ADR 0026, P01, P02, sjablonen in `.github/`).
- Iteraties op het kritieke pad in twee sporen, één testmoment per dag; planning 4–17 december (ADR 0028).
- Inventarisatie van de OVH-server, alleen lezen, in `docs/server.md` met risico's en vragen (#6).
- Django-geraamte: Django 5.2 LTS op Python 3.13, instellingen per omgeving, dertien lege apps, `/gezond`, Nederlands vertaalbestand, bibliotheken vastgezet met hashes (#9).
- Lokale controles: `make check` (twaalf controles uit P03), `make test` en `make eisen` met dekkingsoverzicht; Gitleaks vóór elke commit (#10).
- Basissjabloon in stijl Tempelboekje: ontwerptokens, zelf gehoste lettertypen, eigen pictogrammen, kopbalk, onderste navigatie en voettekst; voorbeeldpagina `/voorbeeld`; toegankelijkheidstest met axe-core in `make check` (#11).
- Browserbeveiliging: CSP zonder inline scripts of stijlen, beveiligingsheaders (o.a. Permissions-Policy, Referrer-Policy, COOP), veilige cookies en een test op CSRF (#12).
- Testomgeving in Docker: app-image (niet-root, alleen-lezen), PostgreSQL met pgvector op een afgesloten netwerk, één `compose.yml` per omgeving, Caddy-fragment; snelheidslimiet van 300 verzoeken per minuut per IP in de app (ADR 0029); de containers draaien op de server zonder open poorten (#13).
- Testomgeving live op `test.hanumanchalisa.nl` met https en een extra wachtwoord in de app (ADR 0030); `/gezond` blijft open voor de bewaking (#15).
- Database met de extensie pgvector voor de kennisbank (ADR 0027); back-up en herstel met vectoren geproefd (#58).
- Dagelijkse back-up: versleuteld met age, naar onwisbare opslag bij OVH, 7 dagen lokaal, melding via Better Stack; script voor de hersteltest (ADR 0031, #16).
- Bewaking: logboek in JSON zonder persoonsgegevens, 90 dagen bewaard; elk uur een controle op fouten en schijfruimte met melding via Better Stack; eigen foutpagina's zonder technische details; uptimecontrole van `/gezond` (ADR 0032, #17).
- Achtergrondtaken als timers op de server in plaats van een cron-container (ADR 0033); onderhoudsmodus met een nette melding, aan en uit zonder code te wijzigen (#18).
- Eigen gebruikersmodel met e-mail als inlognaam, rol student of leraar (alleen te wijzigen met `manage.py zet_rol` op de server), wachtwoorden met Argon2id, links waarvan alleen een hash wordt bewaard (#20).
- E-mail: mailbox info@hanumanchalisa.nl, domein geverifieerd bij Brevo, SPF, DKIM en DMARC in de DNS, testmail met SPF/DKIM/DMARC pass (#19).
- Stations naar thema en zes lagen per vers langs lichaam, gevoel, verstand en ziel (ADR 0034); lagen van alle 43 verzen uitgeschreven in `skill/lagen/` (#33).
- Leerinhoud in de database: verzen, lagen, woorden en oefenvragen; `manage.py importeer_inhoud` leest `skill/` in, herhaalbaar en zonder aanpassingen van Loes te overschrijven (#32).
- Kennisbank in de database: documenten, blokken met een vector en koppelingen aan verzen, personen en thema's; `manage.py importeer_kennis` leest `kennis/` in, alleen goedgekeurde documenten met een toegestane licentie krijgen blokken (#59).
- De referentiebestanden van de skill zijn de eerste kennis van de gids, per vers geknipt en gekoppeld, zodat zoeken op een vers de juiste stukken geeft; aanwijzingen aan de AI blijven erbuiten (#60).
- Mailwachtrij: mails worden eerst opgeslagen en elke minuut via Brevo verstuurd, met maximaal 5 pogingen; platte tekst en HTML in de huisstijl; de tekst wordt na verzenden gewist (#21).
- Inloggen en uitloggen; sessies van 14 dagen of 2 uur voor studenten en 30 minuten / 8 uur voor de leraar; afremmen en blokkeren na foute pogingen, strenger voor de leraar, met een mail bij blokkade (#24).
- Aanmelden met naam, e-mail, wachtwoord (minstens 12 tekens, geen veelgebruikt wachtwoord), herkomst, 16+ en toestemming; altijd dezelfde vervolgpagina, ook bij een bestaand adres; lokveld tegen bots en hooguit 5 aanmeldingen per IP-adres per uur; de bevestigingsmail gaat mee (#22).
- E-mailbevestiging: de link in de mail werkt 24 uur en één keer, pas na een klik op de knop; een nieuwe link aanvragen (hooguit 5 keer per uur, zonder te verraden of een adres bestaat); een link bij inloggen met een onbevestigd adres (#23).
- Wachtwoord vergeten: een herstellink van 1 uur die één keer werkt, zonder te verraden of een adres bestaat, hooguit 5 keer per uur per adres en per IP-adres; na het wijzigen eindigen alle sessies en vervalt een blokkade door foute pogingen (#25).
- Tweestapsverificatie als keuze voor iedereen op `/account/tweestap/`: aanzetten met een QR-code en een controlecode uit de app, 10 herstelcodes die één keer getoond en alleen als hash bewaard worden; na het wachtwoord een code uit de app of een herstelcode (die één keer werkt), afgeremd zoals foute wachtwoorden; uitzetten alleen met het wachtwoord; de leraar ziet een herinnering zolang het uit staat (#26).
- Oefenvragen per station met uitleg in `skill/oefenvragen/`, met een volgnummer per station; de import leest ze in (#34).
- `manage.py exporteer_inhoud` schrijft de leerinhoud terug naar `skill/`, alleen wat in de database anders is; inrichting van het beheerscherm voor verzen, lagen, woorden en oefenvragen, nog niet open (deel van #35).
- Leraarsaccount: wachtwoord van minstens 16 tekens; een mail bij inloggen vanaf een nieuw apparaat of een nieuwe browser (tijd en soort browser, geen locatie); het beheerscherm open op een geheim pad uit `BEHEER_PAD`, alleen voor de leraar (anderen krijgen 404, `/admin/` bestaat niet), met elk half uur opnieuw het wachtwoord bevestigen (#27).
- Beheerscherm voor de inhoud afgerond: een test bewerkt een vers met zijn lagen via het scherm zelf en ziet de wijziging terug in de export; "direct zichtbaar voor studenten" volgt met het versscherm (#37) (#35).
- De cache wist lopende tellingen van foute pogingen niet meer bij veel andere regels (grens van 300 naar 10.000); teksten uit het beheerscherm worden met gewone regeleinden opgeslagen, zodat de export alleen echte wijzigingen toont (#110).
- Elke nacht om 02:00 verdwijnen gebruikte en verlopen links en verlopen sessies (`ruim_tokens_op`, timer `hanuman-opruimen@`); `importeer_kennis` stopt bij een map die niet bestaat, in plaats van de kennisbank te wissen (#112).
- Rechten op één plek (`kern.rechten`): elke pagina is standaard dicht en gaat alleen open met een regel (openbaar, ingelogd of leraar); een test loopt alle adressen langs. "Niet van jou" geeft 404 via `eigen_of_404`, en gedeelde testhulp zet student A, student B en de leraar klaar (#29).
- Welkomscherm op `/` met uitleg, een vers in Devanagari en de knoppen Aanmelden en Inloggen (wie al ingelogd is, gaat door naar Mijn pad); voorlopige teksten voor privacy, voorwaarden en toegankelijkheid, gelinkt vanuit de voettekst van elke pagina; een link "Doneren" in de voettekst zodra `DONATIE_URL` een https-adres is (#31).
- Op de tweestapspagina een knop "Open in je authenticator-app": op een telefoon voeg je het account toe zonder de QR-code te scannen (#116).
- Beveiligingslog: inloggen gelukt en mislukt, blokkade, wachtwoord gewijzigd, tweestapsverificatie aan en uit, foute code, toegang geweigerd en rol gewijzigd komen in `kern.Beveiligingslog`, met tijd, gebruiker-ID en een ingekort IP-adres, zonder e-mailadres, wachtwoord of link; de leraar leest het in het beheerscherm, en na 90 dagen ruimt de nachtelijke opruimtaak het op (#30).
- Mijn account op `/account/`, bereikbaar vanaf Mijn pad: naam wijzigen; wachtwoord wijzigen met het huidige wachtwoord (andere apparaten loggen uit, een mail meldt het); e-mailadres wijzigen met het huidige wachtwoord en een link van 24 uur naar het nieuwe adres, dat pas na bevestigen het inlogadres wordt, met meteen een melding naar het oude adres; foute wachtwoorden afgeremd zoals bij inloggen; de link naar tweestapsverificatie staat nu hier (#28).
- Mijn pad op `/pad/` met de zes stations en hun thema's (ADR 0034), per station hoeveel verzen afgerond zijn, het huidige station met een voortgangsbalk, de tegels "Verder waar je was" en "Vers van de dag" (elke dag een ander vers, wisselt om middernacht Nederlandse tijd) en een stationspagina op `/pad/station/<n>/`; het versscherm op `/vers/<code>/` met de verskaart, zes laag-chips die zonder JavaScript werken en met HTMX alleen het laagvak wisselen, gelezen lagen en afgeronde verzen die bewaard blijven, aanklikbare woorden uit de woordenlijst, vorig en volgend vers; onderste navigatie met Pad en Account (#36, #37).
- Reflecties: in de laag Stilte schrijf je een reflectie bij het vers (hooguit 5.000 tekens, meer per vers mogelijk) en zie je je eerdere reflecties bij dat vers; Mijn reflecties op `/reflecties/` toont ze allemaal, nieuwste eerst, standaard privé, met per reflectie delen met de leraar aan en uit, wijzigen en verwijderen (na bevestiging echt weg); bij de eerste keer delen krijgt Loes een mail met alleen de naam en een link; gedeelde reflecties leest zij tot stap 9 in het beheerscherm, alleen lezen, en niet-gedeelde ziet zij nergens. Feedback: een link "Geef feedback" bij elk vers en op Mijn pad naar `/feedback/` (hooguit 2.000 tekens, 10 per dag), met een mail aan Loes zonder de tekst; zij leest de feedback in het beheerscherm. Onderste navigatie met Reflecties (#38, #42).
- Besluit: meerdere leraren, elke student één leraar en Loes als beheerder; eisen en blauwdruk bijgewerkt, gebouwd in stap 9 (ADR 0035, #122).
