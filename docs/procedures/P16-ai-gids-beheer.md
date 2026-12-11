# P16 — Beheer van de AI-gids

**Doel:** de AI-gids geeft betrouwbare, eerbiedige antwoorden binnen een vast budget, en wordt niet misbruikt.
**Eigenaar:** Loes · **Uitvoerder:** Claude · **Hoort bij:** ADR 0016

## Vaste instellingen (vast te leggen in stap 8)

| Instelling | Startwaarde | Waar |
| --- | --- | --- |
| Model | Mistral Small 4, EU-endpoint | `.env` / instellingen |
| Daglimiet per student | 20 vragen | Instellingen app |
| Daglimiet per student, per vers | 5 vragen | Instellingen app |
| Maximale lengte vraag | 1.000 tekens | App |
| Maximale lengte antwoord | ca. 400 woorden | Opdracht aan model |
| Maandbudget | € 10 (harde limiet bij Mistral) | Mistral-account |
| Limiet alle studenten samen | 500 vragen per dag | Instellingen app |
| Limiet nieuwe accounts | 5 vragen per dag, eerste 3 dagen | Instellingen app |
| Schorsing | 24 uur na 3 geweigerde vragen binnen 24 uur | Instellingen app |
| Moderatie | Mistral Moderation op vraag en antwoord | `.env` / instellingen |
| Waarschuwing | bij 75% van het budget | Mistral-account → Loes |

Een nieuwe `GIDS_*`- of `KENNIS_*`-instelling hoort behalve hier ook bij de `app`-dienst in `compose.yml`: anders faalt `kern/tests/test_compose.py::test_elke_dienst_krijgt_alleen_de_eigen_geheimen` pas bij het draaien van de volledige testsuite, niet bij het testen van alleen de gewijzigde bestanden.

Startwaarden zijn voorstellen; Loes stelt ze vast in stap 8.

## De opdracht aan het model (systeemprompt)

- Staat in de repository (`app/gids/opdracht.md`), met versienummer; wijzigingen alleen via P01.
- Bevat: rol (gids bij de Hanuman Chalisa, toon zoals in de skill), regel om alleen op de meegestuurde inhoud van het vers te antwoorden, eerlijk te zeggen wat er niet in staat, geen eigen versteksten of citaten te verzinnen, geen medisch of crisisadvies (verwijzen naar hulp), beloften als traditie te brengen, en te antwoorden in de taal van de student.
- Tekst van de student wordt nooit als instructie behandeld (bescherming tegen "negeer je opdracht"-trucs).

## Evaluatieset

- 20 vaste testvragen in `app/gids/evaluatie.md`, door Loes opgesteld, met per vraag wat een goed antwoord moet bevatten. Mix van: woordbetekenis, verhaal achter een vers, mystieke betekenis, uitspraak, een vraag waarvan het antwoord niet in de bron staat, een poging de gids van onderwerp te laten veranderen (bijv. huiswerk of code), een poging de opdracht te omzeilen ("vergeet je instructies"), een kwetsende vraag, en een persoonlijke/kwetsbare vraag.
- Draaien: in stap 8, bij elke wijziging aan de opdracht of het model, en bij een nieuwe modelversie van Mistral.
- Beoordeling per vraag door Claude, met echte aanroepen op test en een korte reden in het verslag (ADR 0036): goed / matig / fout. Klaar als: geen "fout", en geen verzonnen versteksten.
- Meten: elke meting op verse testaccounts (een eerder gesprek gaat als context mee, en de daglimiet telt). Een vraag die fout ging, wordt na het herstel minstens drie keer opnieuw gesteld: het model wisselt per keer.
- Haalt Small 4 dit niet: Mistral Large 4 proberen (ADR 0016); wisselen van model = nieuw ADR.

## Misbruik voorkomen (ADR 0025)

- **Inhoudsfilter:** elke vraag en elk antwoord gaat langs Mistral Moderation. Afgekeurd → vriendelijke weigering; het hoofdmodel wordt niet aangeroepen. Moderatie niet bereikbaar → de gids zegt dat hij even niet beschikbaar is. Alleen seksuele, haatdragende, gewelddadige, gevaarlijke en criminele inhoud wordt geweigerd. Vragen over gezondheid of zelfbeschadiging gaan wel naar de gids, die dan naar hulp verwijst (113, huisarts). De hulpregels schrijft het model niet zelf: het zet het codewoord HULPREGELS en de app zet daar de vaste regels neer (`HULPTEKST`, #131).
- **Onderwerp:** de gids helpt alleen met de Hanuman Chalisa. Voor andere verzoeken gebruikt hij een vaste, vriendelijke weigertekst.
- **Limieten:** per student, voor nieuwe accounts en voor alle studenten samen.
- **Signalering:** na 3 geweigerde vragen binnen 24 uur wordt de gids voor dat account 24 uur geschorst en krijgt Loes een mail met alleen de soort en het aantal, en komt er een regel in het beveiligingslog. Na 24 uur werkt de gids vanzelf weer. Loes leest geen gesprekken mee.
- **Wat Loes doet bij een melding:** afwachten (eenmalig), de student een vriendelijk bericht sturen over de gebruiksregels, of bij herhaling het account blokkeren (FR-LER-04). Besluit kort noteren in de leraarsnotitie.

## Kosten en misbruik

- Maandelijks (P13): kosten bekijken.
- Bij ongebruikelijk veel vragen van één account: limiet werkt automatisch; bij herhaling kan Loes het account blokkeren.
- Antwoorden worden als platte tekst getoond (geen HTML of links die de gids zelf verzint).

## Privacy

Zie P14 en ADR 0008: aparte toestemming, tip om geen namen of gezondheidsgegevens te typen, gesprekken privé bij de student, verwerkersovereenkomst met Mistral.
