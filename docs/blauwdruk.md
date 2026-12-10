# Blauwdruk hanumanchalisa.nl

Stand: 4 december 2026 · Loes

> Kopie van het Claude-document "Blauwdruk hanumanchalisa.nl". Dat document is
> leidend; deze kopie wordt bijgewerkt als daar iets verandert.

## Doel en scope

Versie 1 van hanumanchalisa.nl is een leeromgeving waarin een student met een eigen account het pad door de 43 verzen loopt, en waarin Loes en de leraren die zij aanwijst de voortgang volgen en bijsturen. Alles draait op de eigen OVH-server.

**In versie 1:**

- Zelf aanmelden met e-mail en wachtwoord, met e-mailbevestiging (studenten komen via verschillende kanalen binnen).
- Het leerpad: 6 stations naar thema, per vers 6 lagen (klank, woord, verhaal, stemmen, binnenkant, stilte) die de student vrij kan openen, inhoud uit de Hanuman Chalisa-skill. Elke laag spreekt een vaste kant van de mens aan (lichaam, gevoel, verstand, ziel) en eindigt met iets kleins om te doen (ADR 0034).
- Voortgang, oefenvragen per station, reflecties per vers, reciteerlogboek.
- Een AI-gids bij elk vers: de student stelt vragen en krijgt antwoord op basis van de inhoud uit de skill (Mistral Small 4 via het EU-endpoint, met een daglimiet).
- Leraarsomgeving: overzicht van de eigen studenten (Loes: alle), opdrachten, feedback, notities; meerdere leraren, elke student heeft één leraar.
- AVG-basis: toestemming, privacyverklaring, gegevens downloaden en account verwijderen.

**Niet in versie 1:**

- Eigen audio-opnames van de recitatie.
- Betalingen of abonnementen (wel een link voor een vrijwillige donatie).
- Groepen met meerdere leraren per student.
- Een mobiele app (de website werkt wel goed op de telefoon).
- Forum of contact tussen studenten onderling.

## Rollen

Er zijn drie rollen (ADR 0035). Elke student heeft één leraar; Loes is beheerder en ziet alle studenten.

| Rol | Wie | Mag |
| --- | --- | --- |
| Student | Iedereen die zich aanmeldt | Eigen pad volgen, eigen gegevens zien, reflecties delen met de leraar, eigen account downloaden of verwijderen |
| Leraar | Wie Loes daarvoor aanwijst | Eigen studenten zien, opdrachten geven, feedback geven, notities per student, eigen studenten blokkeren |
| Beheerder | Loes | Alles van een leraar voor alle studenten, plus studenten koppelen en verplaatsen, beheerscherm, inhoud en kennisbank |

Een leraars- of beheerdersaccount kan niet via de aanmeldpagina ontstaan. Loes nodigt studenten en leraren uit op haar beheerpagina; de uitgenodigde kiest zelf een wachtwoord en geeft zelf toestemming, en bij elke nieuwe leraar krijgt Loes een mail. De beheerdersrol wordt alleen op de server toegekend. Wordt een student verplaatst, dan gaan gedeelde reflecties, opdrachten en notities mee naar de nieuwe leraar en ziet de vorige niets meer. Feedback gaat naar de eigen leraar en naar Loes.

## Gebruikersreizen

```
Student:  Aanmelden → E-mail bevestigen → Mijn pad → Vers in 6 lagen → Reflectie delen
                                              ↑                              │
                                              │                  alleen als de student deelt
                                    verschijnt in Mijn pad                    ↓
Leraar:   Overzicht → Opdracht geven ← Feedback geven ← Reflectie lezen
```

De student meldt zich aan, bevestigt het e-mailadres en loopt het pad; de leraar ziet reflecties alleen als de student ze deelt, en stuurt bij met feedback en opdrachten die in Mijn pad verschijnen.

## Schermen

Versie 1 heeft 19 schermen: 5 openbaar, 9 voor de student, 5 voor de leraar.

| Deel | Scherm | Wat er gebeurt |
| --- | --- | --- |
| Openbaar | Welkom | Wat de app is, aanmelden of inloggen, link voor een vrijwillige donatie |
| Openbaar | Aanmelden | Naam, e-mail, wachtwoord, bevestiging 16 jaar of ouder, toestemming, "hoe kwam je bij ons?" |
| Openbaar | Inloggen | E-mail en wachtwoord |
| Openbaar | Wachtwoord vergeten | Herstellink per e-mail |
| Openbaar | Privacyverklaring en voorwaarden | Altijd bereikbaar |
| Student | Mijn pad | De 6 stations, voortgang, opdrachten van de leraar, vers van de dag |
| Student | Station | De verzen van dat station en hun status |
| Student | Vers | De 6 lagen, vrij te openen; wat gelezen is wordt bijgehouden; reflectieveld met deelknop; de AI-gids voor vragen over dit vers |
| Student | Oefenen | Vragen na een station, uitslag |
| Student | Woordenlijst | Leerkaarten |
| Student | Reciteren | De hele Chalisa regel voor regel, logboek bijhouden |
| Student | Mijn reflecties | Alles wat ik schreef, met feedback van de leraar |
| Student | Berichten | Feedback en opdrachten van de leraar |
| Student | Mijn account | Gegevens wijzigen, downloaden, account verwijderen |
| Leraar | Overzicht | Alle studenten: station, laatste activiteit, wie stilstaat |
| Leraar | Student | Pad, oefenresultaten, gedeelde reflecties, eigen notitie |
| Leraar | Opdracht geven | Verzen of stations toewijzen, met streefdatum |
| Leraar | Feedback | Reageren op een gedeelde reflectie |
| Leraar | Aanmeldingen | Nieuwe studenten, herkomstkanaal, blokkeren |

## Datamodel

De database heeft 12 tabellen. De leerinhoud (verzen, lagen, vragen) staat apart van wat studenten doen, zodat de inhoud verbeterd kan worden zonder voortgang te verliezen.

**Inhoud** (door Loes beheerd)

| Tabel | Belangrijkste velden |
| --- | --- |
| vers | nummer (D1, D2, 1–40, SD), station, devanagari, transliteratie, vertaling |
| laag | vers, soort (klank, woord, verhaal, stemmen, binnenkant, stilte), tekst, volgorde |
| oefenvraag | station, vraag, antwoordopties, juiste antwoord, uitleg |

**Gebruikers en wat ze doen**

| Tabel | Belangrijkste velden |
| --- | --- |
| gebruiker | naam, e-mail, wachtwoord-hash, rol, e-mail bevestigd, herkomstkanaal (sociale media, tempel of satsang, via een bekende, zoekmachine, anders), toestemming (datum + versie privacyverklaring), toestemming AI-gids (datum), aangemaakt, laatst actief, geblokkeerd |
| voortgang | student, vers, laag, status (open, gelezen, afgerond), datum |
| oefenresultaat | student, vraag, gegeven antwoord, goed/fout, datum |
| reflectie | student, vers, tekst, gedeeld met leraar (standaard nee), datum |
| reciteerlog | student, datum, aantal keer, eventueel notitie |
| opdracht | student, vers of station, toelichting, streefdatum, afgerond |
| feedback | reflectie of opdracht, tekst van de leraar, gelezen door student, datum |
| leraarsnotitie | student, tekst, datum (nooit zichtbaar in de app voor de student; wel in Mijn gegevens en de download, inzagerecht AVG) |
| gidsgesprek | student, vers, vraag, antwoord, gebruikte tokens, datum (privé bij de student, zoals reflecties) |

Wachtwoorden worden nooit leesbaar opgeslagen, alleen als hash door het framework. Bij verwijderen van een account verdwijnen alle gekoppelde rijen mee.

## Toegangsregels en tests

De server controleert bij elke vraag om gegevens wie er vraagt; het scherm verbergen is nooit genoeg. Elke regel hieronder krijgt een automatische test die bij elke wijziging opnieuw draait.

| Regel | Test die het bewijst |
| --- | --- |
| Een student ziet alleen eigen voortgang, reflecties, resultaten en berichten | Student A vraagt via een aangepast adres de reflectie van student B op → geweigerd |
| Een student kan niets van een ander wijzigen | Student A stuurt een wijziging voor de voortgang van B → geweigerd, niets veranderd |
| De leraar ziet een reflectie alleen als die gedeeld is | Niet-gedeelde reflectie opvragen als leraar → niet zichtbaar |
| Leraarsnotities zijn nooit zichtbaar in de app voor studenten; wel in Mijn gegevens (inzagerecht) | Student opent Mijn pad, Berichten of Reflecties → geen leraarsnotitie; de download bevat alleen notities over die student |
| Leraarsschermen alleen voor de leraarsrol | Student opent een leraarsadres → geweigerd |
| Niemand kan zichzelf leraar maken | Aanmelden of profiel wijzigen met rol = leraar → genegeerd |
| Zonder inlog alleen de openbare schermen | Niet ingelogd een studentscherm openen → doorgestuurd naar inloggen |
| Een onbevestigd e-mailadres geeft nog geen toegang tot het pad | Inloggen zonder bevestiging → melding, geen toegang |
| Herhaald fout inloggen wordt afgeremd | 10 foute pogingen achter elkaar → tijdelijke blokkade |
| Verwijderen is echt verwijderen | Account verwijderen → alle rijen van die student weg, gidsgesprekken inbegrepen |
| Een student ziet alleen eigen gidsgesprekken | Student A vraagt het gesprek van B op → geweigerd |
| De AI-gids alleen na toestemming en binnen de daglimiet | Vraag zonder toestemming of boven de limiet → geweigerd, geen aanroep naar Mistral |

## Privacy en AVG

Reflecties op een spirituele tekst kunnen iets zeggen over iemands geloofsovertuiging; dat is een bijzondere persoonsgegeven onder de AVG en vraagt om uitdrukkelijke toestemming. Dit is geen juridisch advies: laat de privacyverklaring vóór livegang toetsen.

- **Uitdrukkelijke toestemming bij aanmelden:** een apart vinkje (niet vooraf aangevinkt) dat de student begrijpt dat reflecties en voortgang worden opgeslagen. Datum en versie van de verklaring worden bewaard.
- **Minimumleeftijd 16 jaar:** in Nederland is onder de 16 toestemming van een ouder nodig. Aanmelden vraagt om bevestiging van 16+.
- **Zo weinig mogelijk gegevens:** naam (mag een roepnaam zijn), e-mail, herkomstkanaal. Geen adres, telefoon of geboortedatum.
- **Delen standaard uit:** een reflectie is privé tot de student zelf op "deel met leraar" drukt; delen kan later weer ingetrokken worden.
- **AI-gids:** vragen gaan naar Mistral via het EU-endpoint. Aparte toestemming bij het eerste gebruik; in de gids een korte tip om geen namen of gezondheidsgegevens te typen; gesprekken blijven privé bij de student en verdwijnen mee met het account. Vóór livegang: verwerkersovereenkomst met Mistral en nagaan dat API-gegevens niet voor training worden gebruikt.
- **Inzage en verwijderen:** in Mijn account kan de student alle eigen gegevens downloaden en het account met alles erin verwijderen.
- **Opslag in de EU:** de OVH-server in een Europees datacenter; back-ups ook in de EU.
- **Verwerkersovereenkomsten:** met OVH (hosting), Brevo (e-mail) en Mistral (AI-gids).
- **Bewaartermijn:** accounts die 12 maanden niet gebruikt zijn krijgen een e-mail en worden een maand later verwijderd als de student niet inlogt.
- **Datalek:** een kort stappenplan; een lek met persoonsgegevens meld je binnen 72 uur bij de Autoriteit Persoonsgegevens.
- **Geen tracking:** geen advertentiecookies of externe analyse; alleen een inlogcookie, dus geen cookiebanner nodig.

## Techniek en hosting

Django met PostgreSQL, in Docker op de OVH-server. Django heeft inloggen, wachtwoordbeveiliging, bescherming tegen veelvoorkomende aanvallen en een beheerscherm al ingebouwd; dat is het deel dat je het minst zelf wilt bouwen.

| Onderdeel | Keuze | Waarom |
| --- | --- | --- |
| Applicatie | Django (Python) | Volwassen accountsysteem, veilige standaarden, beheerscherm voor de leraar |
| Database | PostgreSQL | Betrouwbaar, gratis, goed te back-uppen |
| Webserver | Caddy | Regelt het https-certificaat automatisch |
| Verpakking | Docker Compose | De hele app start en herstart met één commando; zelfde opzet voor test en live |
| E-mail | Brevo (bestaand account) | Bevestigingsmails, wachtwoordherstel, melding van nieuwe feedback, direct een mail aan de eigen leraar bij elke gedeelde reflectie |
| AI-gids | Mistral Small 4 via het EU-endpoint | Europees, goedkoop (ca. $0,15 / $0,60 per miljoen tokens), vaste daglimiet per student; de server stuurt de vraag samen met de inhoud van het vers uit de skill |
| Domein | hanumanchalisa.nl | DNS-record naar het IP-adres van de OVH-server |
| Testomgeving | test.hanumanchalisa.nl | Achter een extra wachtwoord; elke wijziging eerst hier |
| Back-up | Dagelijks database-dump, versleuteld, naar een aparte opslag in de EU | 30 dagen bewaard; herstel één keer per kwartaal oefenen |
| Code | Git-repository (privé) | Elke werkende stap vastgelegd, terug kunnen bij een fout |

Geheimen (databasewachtwoord, Brevo-sleutel, Django-sleutel) staan alleen in een `.env`-bestand op de server, nooit in de code of in een chat.

De server: deze app draait naast Kindstem op dezelfde OVH-server, elk in eigen containers met een eigen database; Caddy stuurt het verkeer per domein naar de juiste app. Vooraf controleren we of geheugen en schijfruimte voor beide volstaan. Het besturingssysteem krijgt automatische beveiligingsupdates; inloggen op de server alleen met een SSH-sleutel, niet met een wachtwoord.

## Beveiligingschecklist

Deze lijst wordt vóór livegang volledig afgevinkt; een open punt betekent: nog niet live.

- [ ] Alle toegangsregels hebben een test, en alle tests slagen
- [ ] Geen geheimen in de code of de Git-geschiedenis (gecontroleerd met een secret-scanner)
- [ ] Django in productiemodus: debug uit, veilige cookies, https verplicht
- [ ] Invoer server-side gecontroleerd; reflecties en antwoorden van de gids worden als platte tekst getoond (geen HTML)
- [ ] Inlogpogingen afgeremd; wachtwoordregels actief
- [ ] Mistral-sleutel alleen op de server; daglimiet per student en een maandbudget bij Mistral ingesteld
- [ ] Afhankelijkheden gescand op bekende lekken (`pip-audit`), en een vaste maandelijkse update-ronde
- [ ] Server: alleen poort 80, 443 en SSH open; SSH alleen met sleutel; automatische beveiligingsupdates aan
- [ ] Database niet bereikbaar van buitenaf
- [ ] Back-up gemaakt én een herstel daadwerkelijk getest
- [ ] Eerst alles op test.hanumanchalisa.nl doorlopen met een student- en een leraarsaccount
- [ ] Review van de code door een tweede AI-model (Gemini of Mistral), met de bevindingen opgelost of bewust geaccepteerd, vooral inloggen, rechten en verwijderen
- [ ] Privacyverklaring getoetst en gepubliceerd; verwerkersovereenkomsten met OVH, Brevo en Mistral afgesloten
- [ ] Foutmeldingen komen in een log, niet op het scherm van de gebruiker

## Bouwvolgorde

Tien stappen, elk klein genoeg om te testen; na elke stap draait de app op de testomgeving en wordt een werkende versie vastgelegd in Git.

1. **Blauwdruk goedgekeurd** (dit document). Klaar als: Loes akkoord is en de open vragen beantwoord zijn.
2. **Klikbaar prototype** als artefact: station 1 volledig, leraarsoverzicht met voorbeeldgegevens. Klaar als: Loes de vorm en de toon goedkeurt.
3. **Server en geraamte:** OVH-server ingericht, Docker, Caddy, lege Django-app op test.hanumanchalisa.nl. Klaar als: de testpagina via https bereikbaar is en back-ups draaien.
4. **Accounts:** aanmelden, e-mailbevestiging via Brevo, inloggen, wachtwoord vergeten, toestemming, rollen. Klaar als: alle toegangstests uit dit document slagen.
5. **Inhoud laden:** de 43 verzen en hun lagen uit de skill in de database. Klaar als: elk vers alle 6 lagen toont.
6. **Leerpad met voortgang:** stations, lagen die vrij te openen zijn, vers van de dag. Klaar als: voortgang na uitloggen en opnieuw inloggen bewaard is.
7. **Reflecties, oefenen, reciteren:** inclusief delen met de leraar. Klaar als: een niet-gedeelde reflectie aantoonbaar onzichtbaar is voor de leraar, en een gedeelde reflectie direct een e-mail naar de eigen leraar stuurt.
8. **AI-gids:** vragen per vers via Mistral, met toestemming, daglimiet en de skill als bron. Klaar als: Claude de evaluatievragen beoordeelt in een verslag voor Loes (ADR 0036), de gids geen eigen versteksten verzint, en de limiet aantoonbaar werkt.
9. **Leraarsomgeving:** overzicht, opdrachten, feedback, notities. Klaar als: een opdracht en feedback van de leraar bij de student verschijnen, met e-mailmelding.
10. **Livegang:** account downloaden en verwijderen, privacyverklaring, beveiligingschecklist volledig afgevinkt, code-review, domein naar productie. Klaar als: alle vinkjes staan.

## Ontwikkelprocedure

Claude bouwt, test en rolt uit vanuit Claude desktop met toegang tot de terminal van de OVH-server; Loes beslist en geeft akkoord; Claude test elke stap (ADR 0036); Loes is de enige eigenaar; de accounts loes@, rakesh@, shahen@, shiven@ en wiraj@sanskritisetu.org zijn allemaal van haar. Vóór livegang laat Loes de code nakijken door een tweede AI-model (Gemini of Mistral) als onafhankelijke reviewer.

### Wie doet wat

| Wie | Taak |
| --- | --- |
| Loes | Enige eigenaar: leraar, inhoud en keuzes; eigenaar GitHub-repository (account RakeshRamkhelawan) en server; akkoord per pull request en per bouwstap; kiest per iteratie de issues; startsein voor live; akkoord op de maandelijkse onderhoudsronde; ontvangt de bewakingsmeldingen; verwerkingsverantwoordelijke onder de AVG, onder eigen naam; DNS en e-mail bij Strato samen met Claude; donatie-account regelen |
| Claude | Code, tests en lokale controles, server inrichten, uitrollen, onderhoud uitvoeren, uitleg per wijziging, privacyverklaring (concept), stappenplannen voor Strato en Brevo |
| Tweede AI-model (Gemini of Mistral) | Onafhankelijke code-review vóór livegang, op aanwijzing van Loes: inloggen, rechten, verwijderen, AI-gids |

### Afspraken voor werken op de server

- Kindstem wordt niet aangeraakt: eigen map, eigen containers, eigen database, eigen gebruiker voor deze app.
- Alles wat iets verwijdert of overschrijft (bestanden, database, containers) gebeurt pas na uitdrukkelijk akkoord van Loes.
- Vóór elke wijziging aan de live site eerst een database-back-up.
- Wachtwoorden en sleutels worden nooit in de chat geplakt; ze worden op de server zelf in het `.env`-bestand gezet.

Toegang tot de server: alleen Loes, met een eigen SSH-sleutel per apparaat (zodat een verloren laptop los af te sluiten is); Claude werkt via de Claude desktop van Loes.

### De vaste ronde per stap

1. **Opdracht** in de vaste vorm: context, taak, eisen, wanneer klaar, wat niet mag veranderen, wat wordt opgeleverd.
2. **Bouwen** met de tests erbij.
3. **Lokaal controleren:** alle tests, plus scans op code (Bandit), bibliotheken (pip-audit) en geheimen (Gitleaks). Alles draait lokaal met één commando dat Claude vóór elke push uitvoert; de uitkomst staat in het verslag van de stap. Geen GitHub Actions, om kosten te vermijden.
4. **Uitrollen naar test.hanumanchalisa.nl.**
5. **Claude test** de stap (lokaal, op test en bij de gids met de evaluatievragen) en zet een testverslag in de pull request; Loes geeft akkoord of feedback (ADR 0036).
6. **Vastleggen:** elk issue op een eigen tak in de GitHub-repository RakeshRamkhelawan/hanuman-chalisa, met een pull request en stapverslag; pas na akkoord van Loes samengevoegd met de hoofdtak. De issues staan op een kanbanbord en worden gepland in iteraties van maximaal 5 dagen (ADR 0026).
7. **Pas daarna naar live** (vanaf stap 10 van de bouwvolgorde), na een uitdrukkelijk startsein van Loes.

### Testen

- **Onderdeeltests:** per functie, bijvoorbeeld dat voortgang goed wordt opgeslagen.
- **Routetests:** complete wegen van begin tot eind, zoals aanmelden → bevestigen → vers lezen → reflectie delen → feedback zien.
- **Toegangstests:** de regels uit het onderdeel Toegangsregels.
- **Testverslag:** per stap test Claude lokaal, op test en bij de gids, en zet de uitkomst in de pull request; Loes mag zelf kijken, maar dat is geen voorwaarde (ADR 0036).
- **Aanvalstest op de testomgeving:** een automatische scan van de draaiende site (OWASP ZAP) vóór livegang en na grote wijzigingen.

### Van test naar live en terug

- Elke live-versie krijgt een versienummer.
- Uitrollen: back-up maken, nieuwe versie starten, databasewijzigingen doorvoeren, controleren dat de site werkt.
- Terugdraaien bij een fout: vorige versie starten en zo nodig de back-up van vlak ervoor terugzetten.

### Na de livegang

- **Bewaking:** een gratis externe uptime-dienst mailt Loes als de site onbereikbaar is, foutlogboek op de server, waarschuwing bij weinig schijfruimte.
- **Onderhoud:** één vaste ronde per maand, uitgevoerd door Claude na akkoord van Loes: updates van server en bibliotheken, scans opnieuw, back-up-herstel eens per kwartaal oefenen.
- **Verbeteren met gebruikers:** een knop "Geef feedback" bij elk vers en op het overzicht; reacties komen bij Loes binnen en worden per ronde verwerkt.
- **Datalek:** 1) lek dichten, 2) vastleggen wat er gebeurd is, 3) inschatten welke gegevens en wie, 4) binnen 72 uur melden bij de Autoriteit Persoonsgegevens als er risico is, 5) betrokkenen informeren bij hoog risico.

### Domein, e-mail en donatie

- **Domein bij Strato:** DNS-records voor hanumanchalisa.nl, www en test naar het IP-adres van de OVH-server; Loes en Claude doen dit samen, stap voor stap.
- **E-mail via Brevo:** afzender info@hanumanchalisa.nl (eerst nagaan of die mailbox bestaat, anders aanmaken); domein verifiëren en SPF, DKIM en DMARC in de DNS bij Strato zetten, zodat mails niet in de spam belanden.
- **Donatie:** later, via een account gekoppeld aan Loes' rekening; de link verschijnt pas als die er is.
- **Privacyverklaring:** Claude schrijft het concept in stap 10; Loes staat er onder haar eigen naam als verwerkingsverantwoordelijke in, met contactadres info@hanumanchalisa.nl; laten toetsen blijft aan te raden.

## Stijl en toegankelijkheid

De stijl volgt het traditionele Chalisa-boekje van Loes: warm saffraan en oranjerood, goud, crème en diep indigo voor het Devanagari. Om rustig te kunnen lezen worden die kleuren gedoseerd: saffraan en goud als lijst en accent, crème als leesvlak.

| Element | Keuze |
| --- | --- |
| Hoofdkleur | Saffraan / oranjerood, voor kopbalken, knoppen en de stations |
| Accent | Goud, voor de stralenkrans-motieven, voortgang en afgeronde verzen |
| Leesvlak | Crème, met donkere tekst |
| Devanagari | Diep indigo, groot gezet, zoals in het boekje |
| Koppen | Een warme schreefletter; Devanagari in een open lettertype zoals Noto Serif Devanagari |
| Motieven | Eigen getekende stralenkrans, lotus en ornamentranden, geïnspireerd op het boekje |
| Beeld | Niet de prent van het boekje zelf, want de rechten daarvan zijn onbekend; wel eigen ornamenten of oude prenten van vóór 1929 die vrij zijn |

**Toegankelijkheid (doel: WCAG 2.1 niveau AA)**

- Contrast minstens 4,5 : 1 voor tekst. Crème letters op saffraan, zoals op het boekje, halen dat vaak niet: knoppen krijgen daarom donkere tekst op saffraan of witte tekst op dieprood.
- Leestekst minstens 18 px, Devanagari minstens 24 px; alles vergroot mee met de instellingen van de bezoeker.
- Volledig te bedienen met het toetsenbord, met zichtbare focus.
- Devanagari gemarkeerd als Hindi, zodat schermlezers het juist uitspreken; afbeeldingen met een beschrijving.
- Geen informatie alleen via kleur (afgerond = goud én een vinkje).
- Bewegingen uit als de bezoeker dat in het systeem heeft ingesteld.
- Werkt even goed op de telefoon als op de computer.

De stijl wordt concreet in het klikbare prototype (stap 2) en daar door Loes goedgekeurd.

## Besluiten

Alle open vragen zijn op 4 december 2026 beantwoord en hierboven verwerkt.

| Vraag | Besluit |
| --- | --- |
| Techniek en server | Django + PostgreSQL + Docker, naast Kindstem op de bestaande OVH-server |
| Herkomstkanalen | Sociale media, tempel of satsang, via een bekende, zoekmachine (plus "anders") |
| Betaling | Gratis, met een link voor een vrijwillige donatie |
| Lagen | Vrij bladeren; de leraar ziet wat gelezen is |
| Melding bij gedeelde reflectie | Direct een e-mail aan de eigen leraar |
| Minimumleeftijd | 16 jaar |
| Inactieve accounts | Waarschuwing na 12 maanden zonder gebruik, verwijderd na 1 maand zonder reactie |
| Code-review | Door een tweede AI-model (Gemini of Mistral), vóór livegang; geen menselijke reviewer (bewust geaccepteerd risico) |
| Werkomgeving | Claude desktop met terminaltoegang tot de OVH-server |
| Team | Alleen Loes; de accounts loes@, rakesh@, shahen@, shiven@ en wiraj@sanskritisetu.org zijn allemaal van haar |
| Servertoegang | Alleen Loes, een SSH-sleutel per apparaat |
| Git | Per issue een eigen tak en pull request; samenvoegen na akkoord van Loes; kanbanbord met iteraties van maximaal 5 dagen |
| Controles | Lokaal, één commando vóór elke push; geen GitHub Actions |
| Testen | Claude test elke stap en levert een testverslag; Loes geeft akkoord (6 december 2026, ADR 0036) |
| Startsein live | Loes |
| Bewaking | Gratis externe uptime-dienst, meldingen per e-mail aan Loes |
| Onderhoud | Maandelijks door Claude, na akkoord van Loes |
| Feedbackknop | Ja, bij elk vers en op het overzicht |
| AI-gids | In versie 1: Mistral Small 4 via het EU-endpoint, met daglimiet en aparte toestemming |
| Domein | Geregistreerd bij Strato; DNS-wijzigingen doen Loes en Claude samen |
| Afzender e-mail | info@hanumanchalisa.nl (mailbox nog controleren) |
| Donatie | Later, via een account gekoppeld aan Loes' rekening |
| Inhoud | Loes verbetert doorlopend samen met Claude, ook op basis van reacties van gebruikers |
| Privacyverklaring | Concept door Claude; Loes is verwerkingsverantwoordelijke onder haar eigen naam |
| Stijl | Naar het traditionele Chalisa-boekje: saffraan, goud, crème, indigo; toegankelijk volgens WCAG 2.1 AA |
| Architectuurbesluiten | Per onderwerp een ADR in de repository, map docs/adr |
| Stations en lagen (5 december 2026) | Stations naar thema; elke laag spreekt een vaste kant van de mens aan (lichaam, gevoel, verstand, ziel) en eindigt met iets kleins om te doen; wetenschap eerlijk benoemd (ADR 0034) |
| Meerdere leraren (6 december 2026) | Elke student heeft één leraar, Loes is beheerder; bij verplaatsen gaat alles mee, ook notities; feedback naar de eigen leraar en naar Loes (ADR 0035) |
| Beheerpagina (10 december 2026) | Loes nodigt studenten en leraren uit per mail, wijzigt naam en e-mail, laat een leraar stoppen en verwijdert accounts; de beheerdersrol blijft op de server (ADR 0041) |
