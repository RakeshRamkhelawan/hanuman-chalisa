# E1 — Functionele eisen

Wat de app moet kunnen, per onderdeel. Elke eis heeft een nummer, een prioriteit en een toetsbaar criterium.

**Prioriteit (MoSCoW):** **M** = moet in versie 1 · **S** = zou in versie 1 moeten, mag schuiven bij tijdgebrek (alleen met akkoord van Loes) · **C** = kan, als er ruimte is · **W** = niet in versie 1.

**Rollen:** *bezoeker* (niet ingelogd), *student*, *leraar* (begeleidt de eigen studenten), *beheerder* (Loes: alles van een leraar, voor alle studenten, plus beheer; ADR 0035). Waar "leraar" staat, geldt het ook voor de beheerder.

---

## OPN — Openbare pagina's

| Nr | Eis | Prio | Toetsbaar als |
| --- | --- | --- | --- |
| FR-OPN-01 | Welkomstpagina legt in gewone taal uit wat de app is, met knoppen Aanmelden en Inloggen | M | Pagina bereikbaar zonder inlog; beide knoppen werken |
| FR-OPN-02 | Privacyverklaring, voorwaarden en toegankelijkheidsverklaring zijn vanaf elke pagina bereikbaar | M | Link in de voettekst van elke pagina |
| FR-OPN-03 | Link voor een vrijwillige donatie, alleen zichtbaar als Loes een donatie-adres heeft ingesteld | S | Zonder instelling geen link; met instelling wel |
| FR-OPN-04 | Pagina `/gezond` voor de bewaking, zonder persoonsgegevens | M | Geeft "ok" en status 200 als app en database werken |
| FR-OPN-05 | Voorwaarden bevatten gebruiksregels voor de gids (wel: vragen over de Chalisa; niet: kwetsende, schadelijke of onderwerpvreemde vragen) | M | Tekst aanwezig en gelinkt vanuit de gids |

## ACC — Account

| Nr | Eis | Prio | Toetsbaar als |
| --- | --- | --- | --- |
| FR-ACC-01 | Aanmelden met naam (roepnaam mag), e-mail, wachtwoord, herkomstkanaal (sociale media, tempel of satsang, via een bekende, zoekmachine, anders) | M | Account wordt aangemaakt met deze velden |
| FR-ACC-02 | Bij aanmelden bevestigt de student 16 jaar of ouder te zijn en geeft uitdrukkelijke toestemming (vinkje, niet vooraf aangevinkt); datum en versie van de privacyverklaring worden opgeslagen | M | Zonder beide vinkjes geen account; toestemming staat in de database |
| FR-ACC-03 | E-mailbevestiging: na aanmelden een mail met bevestigingslink (24 uur geldig); zonder bevestiging geen toegang tot het pad | M | Onbevestigd inloggen geeft melding; link na 24 uur ongeldig |
| FR-ACC-04 | Inloggen met e-mail en wachtwoord; uitloggen | M | Werkt; na uitloggen geen toegang meer |
| FR-ACC-05 | Wachtwoord vergeten: herstellink per mail (1 uur geldig, één keer bruikbaar) | M | Link werkt één keer; daarna en na 1 uur ongeldig |
| FR-ACC-06 | Meldingen verraden niet of een e-mailadres al een account heeft (aanmelden, inloggen, herstel) | M | Zelfde melding voor bestaand en niet-bestaand adres |
| FR-ACC-07 | Mijn account: naam en wachtwoord wijzigen; e-mail wijzigen met bevestiging op het nieuwe adres | M | Wijzigingen werken; nieuw adres pas actief na bevestiging |
| FR-ACC-08 | Tweestapsverificatie (app-code) is een keuze voor student en beheerder en verplicht voor een leraar (ADR 0023, 0035); aan- en uitzetten in Mijn account, met eenmalige herstelcodes | M | Aanzetten, inloggen met code en uitzetten werken voor student, leraar en beheerder |
| FR-ACC-09 | Beheerder zonder tweestapsverificatie ziet bij elke keer inloggen een herinnering om het aan te zetten; een leraar zonder tweestapsverificatie ziet geen studentgegevens, alleen de vraag om het aan te zetten (ADR 0035) | S | Herinnering zichtbaar zolang het uit staat; leraar zonder tweestap krijgt geen studentgegevens |
| FR-ACC-10 | De rol beheerder kan alleen op de server worden toegekend, nooit via de app. Een leraar ontstaat alleen via een uitnodiging van de beheerder op de beheerpagina; de beheerder krijgt bij elke nieuwe leraar een mail (ADR 0041) | M | Geen formulier of verzoek kan de rol wijzigen, behalve uitnodigen en laten stoppen door de beheerder; geen enkel verzoek maakt een beheerder |
| FR-ACC-11 | E-mail aan de leraar of beheerder bij inloggen op diens account vanaf een nieuw apparaat of nieuwe browser (ADR 0023) | M | Mail komt aan bij eerste login op nieuw apparaat |
| FR-ACC-12 | Bescherming tegen nepaccounts: max. 5 aanmeldingen per IP-adres per uur, en een onzichtbaar lokveld voor bots; geen externe captcha (ADR 0025) | M | 6e aanmelding binnen het uur geweigerd; ingevuld lokveld → geen account, nette melding |

## PAD — Leerpad

| Nr | Eis | Prio | Toetsbaar als |
| --- | --- | --- | --- |
| FR-PAD-01 | Mijn pad toont de 6 stations met per station de voortgang (aantal verzen afgerond / totaal; een vers telt mee als de student het als afgerond markeert, besloten door Loes op 6 december 2026) | M | Juiste aantallen per station |
| FR-PAD-02 | Stations naar thema (ADR 0034): 1 De spiegel poetsen; wie Hanuman is (D1, D2, 1–5), 2 Zijn aard (6–10), 3 Het levenskruid en Rama's omhelzing (11–15), 4 Wat hij deed (16–20), 5 De wachter (21–30), 6 De gaven en het wonen in het hart (31–40, SD) | M | Indeling klopt met de inhoud |
| FR-PAD-03 | Opdrachten van de leraar staan bovenaan Mijn pad, met streefdatum | M | Nieuwe opdracht verschijnt direct |
| FR-PAD-04 | Vers van de dag: elke dag een ander vers, voor iedereen hetzelfde | S | Wisselt om middernacht (Nederlandse tijd) |
| FR-PAD-05 | "Verder waar je was": link naar het laatst geopende vers | S | Na inloggen zichtbaar en correct |

## VRS — Vers en lagen

| Nr | Eis | Prio | Toetsbaar als |
| --- | --- | --- | --- |
| FR-VRS-01 | Versscherm toont Devanagari, transliteratie en Nederlandse vertaling | M | Alle 43 verzen compleet |
| FR-VRS-02 | Zes lagen per vers: klank, woord, verhaal, stemmen, binnenkant, stilte; vrij te openen in elke volgorde | M | Elke laag opent; volgorde niet afgedwongen |
| FR-VRS-03 | Het openen van een laag wordt opgeslagen als "gelezen" (met datum); de student kan een vers als "afgerond" markeren | M | Voortgang blijft na uitloggen bewaard |
| FR-VRS-04 | Laag Woord: tik op een woord toont de betekenis (uit de woordenlijst) | S | Woorden met een lemma zijn aanklikbaar |
| FR-VRS-05 | Laag Klank: uitspraakhulp in Nederlandse spelling met lettergrepen; meezingmodus licht per halve regel op | M / S | Uitspraakhulp M; meezingmodus S |
| FR-VRS-06 | Laag Stilte: vraag om bij stil te staan, regel om te herhalen, reflectieveld (zie REF) | M | Aanwezig bij elk vers |
| FR-VRS-07 | Navigatie vorig/volgend vers en terug naar het station | M | Werkt bij eerste en laatste vers |

## REF — Reflecties

| Nr | Eis | Prio | Toetsbaar als |
| --- | --- | --- | --- |
| FR-REF-01 | Student schrijft een reflectie per vers (meerdere mogelijk), max. 5.000 tekens | M | Opslaan en terugzien werkt |
| FR-REF-02 | Een reflectie is standaard privé; de student kan per reflectie "deel met leraar" aan- en weer uitzetten | M | Leraar ziet alleen gedeelde reflecties |
| FR-REF-03 | Bij delen krijgt Loes direct een e-mail (zonder de inhoud van de reflectie in de mail, alleen een link) | M | Mail komt aan; bevat geen reflectietekst |
| FR-REF-04 | Mijn reflecties: overzicht van alle eigen reflecties, met eventuele feedback van de leraar | M | Compleet en gesorteerd op datum |
| FR-REF-05 | Student kan eigen reflectie wijzigen en verwijderen | M | Verwijderd = weg uit database |

## OEF — Oefenen

| Nr | Eis | Prio | Toetsbaar als |
| --- | --- | --- | --- |
| FR-OEF-01 | Per station 5–10 meerkeuzevragen, met uitleg na het antwoorden | M | Vragen en uitleg verschijnen |
| FR-OEF-02 | Resultaten worden opgeslagen; de student ziet de eigen score per station | M | Score klopt met antwoorden |
| FR-OEF-03 | Oefenen mag opnieuw; het beste en het laatste resultaat worden getoond | S | Beide zichtbaar |

## WRD — Woordenlijst

| Nr | Eis | Prio | Toetsbaar als |
| --- | --- | --- | --- |
| FR-WRD-01 | Doorzoekbare woordenlijst (namen, begrippen) uit de skill | M | Zoeken op woord geeft resultaat |
| FR-WRD-02 | Leerkaarten: woord voorkant, betekenis achterkant, met "ken ik / nog oefenen" | S | Status per woord wordt bewaard |

## REC — Reciteren

| Nr | Eis | Prio | Toetsbaar als |
| --- | --- | --- | --- |
| FR-REC-01 | Reciteerscherm: de hele Chalisa regel voor regel, met transliteratie | M | Alle 43 verzen in volgorde |
| FR-REC-02 | Logboek: student noteert datum en aantal keer gereciteerd (optioneel notitie) | M | Wordt bewaard en getoond |
| FR-REC-03 | Leerschema van vier weken (blokken uit de skill) als hulp | S | Schema zichtbaar met huidige week |

## GDS — AI-gids

| Nr | Eis | Prio | Toetsbaar als |
| --- | --- | --- | --- |
| FR-GDS-01 | Bij elk vers kan de student een vraag stellen aan de gids | M | Vraag stellen en antwoord krijgen werkt |
| FR-GDS-02 | Vóór het eerste gebruik geeft de student aparte toestemming (met uitleg dat vragen naar Mistral in de EU gaan); intrekken kan in Mijn account | M | Zonder toestemming geen vraag mogelijk |
| FR-GDS-03 | De gids antwoordt op basis van de inhoud van dat vers uit de skill, zegt het als iets niet in de bron staat, en verzint geen versteksten | M | Evaluatieset P16: geen "fout" |
| FR-GDS-04 | Daglimiet per student (instelbaar, start 20); bij bereiken een vriendelijke melding | M | 21e vraag geweigerd zonder aanroep naar Mistral |
| FR-GDS-05 | Vraag max. 1.000 tekens; antwoord max. ca. 400 woorden | M | Langere vraag geweigerd |
| FR-GDS-06 | Gesprekken per vers worden bewaard en zijn alleen voor de student zichtbaar | M | Toegangstest |
| FR-GDS-07 | Bij kwetsbare of medische vragen verwijst de gids naar passende hulp en geeft geen advies | M | Evaluatievraag hierover goed beoordeeld |
| FR-GDS-08 | Tip in de gids: typ geen namen of gezondheidsgegevens | M | Zichtbaar bij het invoerveld |
| FR-GDS-09 | Als Mistral niet bereikbaar is of het budget op is: nette melding, de rest van de app werkt door | M | Test met uitgeschakelde sleutel |
| FR-GDS-10 | Antwoord verschijnt stap voor stap (streaming) | C | — |
| FR-GDS-11 | De gids blijft bij het onderwerp: alleen vragen over de Hanuman Chalisa, het vers en de achtergrond ervan; andere verzoeken (huiswerk, code, algemeen gesprek) weigert hij vriendelijk | M | Evaluatievragen hierover goed beoordeeld |
| FR-GDS-12 | Inhoudsfilter: elke vraag wordt vóór verzenden en elk antwoord vóór tonen gecontroleerd met Mistral Moderation; afgekeurde vragen worden vriendelijk geweigerd zonder aanroep van het hoofdmodel, afgekeurde antwoorden niet getoond (ADR 0025) | M | Test met nep-moderatie: afgekeurde vraag → geen aanroep hoofdmodel |
| FR-GDS-13 | Limiet voor alle studenten samen (start 500 vragen per dag) en een lagere limiet voor nieuwe accounts (start 5 per dag in de eerste 3 dagen) | M | Boven de limiet geweigerd met nette melding |
| FR-GDS-14 | Signalering zonder meelezen: na 3 geweigerde vragen binnen 24 uur wordt de gids voor dat account 24 uur uitgeschakeld en krijgen de eigen leraar en de beheerder een melding met alleen soort en aantal, nooit de tekst | M | Melding bevat geen vraagtekst; gids na 24 uur weer beschikbaar |
| FR-GDS-15 | Limiet per student, per vers, per dag (instelbaar, start 5), naast de bestaande daglimieten; bij bereiken een vriendelijke melding die het vers noemt, een ander vers blijft gewoon beschikbaar | M | 6e vraag over hetzelfde vers geweigerd zonder aanroep naar Mistral; een ander vers blijft die dag bereikbaar |

## KEN — Kennisbank voor de gids (ADR 0027)

| Nr | Eis | Prio | Toetsbaar als |
| --- | --- | --- | --- |
| FR-KEN-01 | Kennisdocumenten staan als Markdown in de map `kennis/` van de repository, met een verplichte kop: titel, bron, auteur of traditie, soort, licentie, gekoppelde verzen, thema's, status, goedgekeurd door/op | M | Document zonder volledige kop wordt niet ingelezen (melding) |
| FR-KEN-02 | Alleen documenten met status `goedgekeurd` worden door de gids gebruikt | M | Document met status `concept` komt nooit in een antwoord |
| FR-KEN-03 | Importcommando knipt documenten in blokken, maakt vectoren met Mistral Embed en slaat ze op in PostgreSQL (pgvector); herhaalbaar: gewijzigde of verwijderde documenten worden bijgewerkt of verwijderd | M | Twee keer importeren verandert niets; gewijzigd document → alleen dat document opnieuw |
| FR-KEN-04 | Bij een gidsvraag zoekt de app de best passende blokken op betekenis (start: 6), met voorrang voor blokken gekoppeld aan het huidige vers, en stuurt die mee naast de inhoud van het vers | M | Test: vraag over een thema elders in de kennisbank vindt het juiste blok |
| FR-KEN-05 | De gids noemt bij zijn antwoord de bron (titel en auteur/traditie) van de gebruikte blokken | M | Bronregel onder elk antwoord |
| FR-KEN-06 | Verbanden: blokken zijn gekoppeld aan verzen, personen, episodes en thema's uit de kop; zoeken kan daarop filteren | S | Filter op vers geeft alleen gekoppelde blokken |
| FR-KEN-07 | De leraar ziet een overzicht van de kennisbank: documenten, status, licentie, aantal blokken, laatste import | S | Overzicht klopt met de map |
| FR-KEN-08 | Licentie verplicht en beperkt tot: eigen tekst, samenvatting in eigen woorden met bronvermelding, publiek domein (vóór 1929), of met schriftelijke toestemming | M | Document met andere licentie wordt niet ingelezen |
| FR-KEN-09 | De bestaande skill (`skill/`) is de eerste inhoud van de kennisbank | M | Alle referentiebestanden van de skill ingelezen |

## FBK — Feedback

| Nr | Eis | Prio | Toetsbaar als |
| --- | --- | --- | --- |
| FR-FBK-01 | Knop "Geef feedback" bij elk vers en op Mijn pad; max. 2.000 tekens | M | Feedback komt bij de eigen leraar en bij de beheerder binnen (ADR 0035) |
| FR-FBK-02 | Leraar markeert feedback als verwerkt / niet verwerkt met korte notitie | S | Status wordt bewaard |

## OPD — Opdrachten en berichten

| Nr | Eis | Prio | Toetsbaar als |
| --- | --- | --- | --- |
| FR-OPD-01 | Leraar geeft een student een opdracht: vers of station, toelichting, streefdatum | M | Verschijnt bij de student |
| FR-OPD-02 | Student kan een opdracht als afgerond markeren | M | Leraar ziet de status |
| FR-OPD-03 | Leraar reageert op een gedeelde reflectie; de student krijgt een e-mail (zonder inhoud, met link) en ziet de reactie bij de reflectie | M | Mail en weergave werken |
| FR-OPD-04 | Berichten: overzicht van opdrachten en feedback, ongelezen gemarkeerd | M | Ongelezen-teller klopt |

## LER — Leraarsomgeving

| Nr | Eis | Prio | Toetsbaar als |
| --- | --- | --- | --- |
| FR-LER-01 | Overzicht van de eigen studenten (beheerder: alle studenten): naam, huidig station, laatste activiteit, markering "staat stil" (14 dagen geen activiteit) | M | Gegevens kloppen |
| FR-LER-02 | Per student: pad met gelezen lagen, oefenresultaten, gedeelde reflecties, opdrachten | M | Geen niet-gedeelde reflecties of gidsgesprekken zichtbaar |
| FR-LER-03 | Notities per student met de naam van wie ze schreef; zichtbaar voor de huidige leraar van de student (ook notities van eerdere leraren) en de beheerder; de student ziet ze nooit in de app, wel in Mijn gegevens (inzagerecht AVG art. 15, besluit Loes 8 december 2026, #148) | M | Toegangstest |
| FR-LER-04 | Aanmeldingen: nieuwe studenten met herkomstkanaal; student blokkeren en deblokkeren (leraar: eigen studenten; beheerder: iedereen) | M | Geblokkeerde student kan niet inloggen |
| FR-LER-05 | Feedback-overzicht (zie FBK): leraar ziet feedback van de eigen studenten, beheerder alle feedback | M | Juiste feedback zichtbaar |
| FR-LER-06 | Lagen of verzen voor een student als aandachtspunt markeren | C | — |
| FR-LER-07 | Elke student heeft één begeleider (leeg = de beheerder); de beheerder koppelt en verplaatst studenten, ook bij overdracht als een leraar stopt; elke koppeling in het beveiligingslog; de student ziet wie de begeleider is (ADR 0035) | M | Na verplaatsen ziet de nieuwe leraar alles (gedeelde reflecties, reacties, opdrachten, oefenresultaten, notities) en de vorige niets meer |
| FR-LER-08 | Een leraar ziet alleen de eigen studenten; elk adres van een andere student geeft 404 (ADR 0035) | M | Toegangstest met twee leraren |
| FR-LER-09 | Beheerpagina: de beheerder nodigt een student of leraar uit met naam, e-mailadres en (bij een student) leraar; de uitgenodigde kiest via de link (7 dagen, eenmalig) zelf een wachtwoord en geeft zelf toestemming; pas dan ontstaat het account (ADR 0041) | M | Account pas na de link; geen uitnodiging voor een bestaand adres; alleen de beheerder komt op de pagina, anderen krijgen 404 |
| FR-LER-10 | De beheerder stuurt een uitnodiging opnieuw (de oude link vervalt) of trekt haar in, en wijzigt naam en e-mailadres van een student of leraar; een nieuw adres geldt pas na de link in de mail (zoals FR-ACC-07) | M | Oude link werkt niet meer; e-mail pas na bevestiging gewijzigd |
| FR-LER-11 | Een leraar laten stoppen: de rol wordt student, de studenten gaan naar een gekozen leraar of naar de beheerder, en elke sessie van de leraar vervalt (ADR 0041) | M | Studenten verplaatst; oude sessie geeft geen toegang meer |
| FR-LER-12 | De beheerder verwijdert een account van een student of leraar na bevestiging, zoals FR-PRV-02; studenten van een verwijderde leraar vallen onder de beheerder; de beheerder zelf is hier niet te wijzigen of te verwijderen | M | Account weg; studenten bij de beheerder |
| FR-LER-13 | Een dashboard voor de beheerder: studenten in cijfers, voortgang per station, wat wacht (feedback, reflecties zonder reactie, uitnodigingen, leraren met hun studenten) en hoe gids en site het doen (vragen en geschatte kosten deze maand, laatste back-up, niet verstuurde mail, mislukte inlogpogingen); alleen aantallen (#171) | S | Alleen de beheerder; geen tekst van studenten; waarschuwing bij een mislukte of te oude back-up |
| FR-LER-14 | Een leraar of beheerder heeft in de onderste navigatie een knop naar de leraarsomgeving (#171) | M | Vanaf het leerpad met één klik in de leraarsomgeving |

## INH — Inhoudsbeheer

| Nr | Eis | Prio | Toetsbaar als |
| --- | --- | --- | --- |
| FR-INH-01 | Importcommando laadt verzen, lagen, woordenlijst en oefenvragen uit `skill/` in de database; opnieuw draaien overschrijft niets wat Loes heeft aangepast zonder bevestiging | M | Import is herhaalbaar en veilig |
| FR-INH-02 | Loes bewerkt verzen, lagen, woordenlijst en oefenvragen via het beheerscherm | M | Wijziging direct zichtbaar voor studenten |
| FR-INH-03 | Exportcommando schrijft de inhoud terug naar `skill/` (P15) | S | Export is gelijk aan de database |
| FR-INH-04 | Teksten van de app (knoppen, meldingen) staan in vertaalbestanden, zodat Engels later kan | M | Geen vaste Nederlandse teksten in code of templates |

## PRV — Privacyfuncties

| Nr | Eis | Prio | Toetsbaar als |
| --- | --- | --- | --- |
| FR-PRV-01 | Gegevens downloaden: alle eigen gegevens als bestand (JSON en leesbaar overzicht) | M | Bevat alle tabellen met gegevens van de student, niets van anderen |
| FR-PRV-02 | Account verwijderen: na bevestiging met wachtwoord direct alles verwijderd (reflecties, gesprekken, voortgang, logboek, feedback) | M | Geen rijen van de student meer in de database |
| FR-PRV-03 | Inactieve accounts: na 12 maanden zonder inloggen een e-mail; na nog 1 maand zonder inloggen automatisch verwijderd | M | Test met verschoven datum |
| FR-PRV-04 | Toestemming AI-gids intrekken; bestaande gesprekken kunnen dan ook verwijderd worden | M | Na intrekken geen gidsvragen meer mogelijk |
| FR-PRV-05 | Lijst van verwijderde accounts (alleen intern kenmerk + datum, geen inhoud), om na een back-upherstel opnieuw te verwijderen (P11) | M | Lijst bevat geen persoonsgegevens |

## MAIL — E-mails

| Nr | Eis | Prio | Toetsbaar als |
| --- | --- | --- | --- |
| FR-MAIL-01 | Mails: bevestiging, wachtwoordherstel, wijziging e-mail, feedback/opdracht van leraar (aan student), gedeelde reflectie (aan de eigen leraar) en nieuwe feedback (aan de eigen leraar en de beheerder), waarschuwing inactiviteit | M | Elke mail heeft een test |
| FR-MAIL-02 | Afzender info@hanumanchalisa.nl; Nederlandstalig; platte tekst + eenvoudige HTML-versie | M | Beide versies aanwezig |
| FR-MAIL-03 | Mails bevatten nooit inhoud van reflecties, gesprekken of feedback, alleen een link | M | Test op inhoud van de mail |
| FR-MAIL-04 | Mislukte mails worden opnieuw geprobeerd (wachtrij) en gelogd | M | Test met tijdelijk onbereikbare mailserver |

## W — Bewust niet in versie 1

Eigen audio-opnames · betalingen · groepen (meerdere leraren per student) · mobiele app · contact tussen studenten · inloggen met Google/Facebook · Engelse vertaling (wel voorbereid, FR-INH-04).
