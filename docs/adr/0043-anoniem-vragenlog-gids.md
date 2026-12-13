# 0043. Anoniem vragenlog voor de gids: zicht op gaten in de kennisbank

- **Status:** Voorstel
- **Datum:** 2026-12-13
- **Besloten door:** nog te besluiten (Loes)

## Context

De gids zoekt bij elke vraag door de kennisbank (ADR 0027), maar die dekt nog niet alles: van de
43 verzen hadden er 14 tot voor kort maar 1 extern document naast de skill. Er was geen manier om
te zien wélke vragen onbeantwoord of mager beantwoord blijven, zonder de gesprekken zelf in te
zien — en dat laatste is uitgesloten: een gidsgesprek is en blijft privé bij de student (ADR 0008,
P14), ook voor Loes.

## Besluit

Een los logboek, **zonder enige koppeling aan de gebruiker** (geen ID, geen sessie, geen
tijdsvenster dat tot een account te herleiden is): per vraag aan de gids wordt weggeschreven welk
vers het betrof, de volledige vraagtekst, en of er kennisblokken zijn gevonden (en zo ja, of
daarvan iets van dit vers zelf kwam). Het log staat los van `Gesprek`/`Bericht` (FR-GDS-*) en kan
dus nooit naar een student worden teruggeleid, ook niet achteraf via tijdstip of IP: er wordt
helemaal niets van die aard in opgeslagen.

Dit is dezelfde manier van anonimiseren als bij de signalering van misbruik (FR-GDS-14): daar gaat
ook alleen de soort en het aantal naar Loes, nooit de tekst of de student. Hier is het net
andersom — wél de tekst, nooit de student.

## Overwogen alternatieven

- **Alleen de categorie loggen** (bijv. "geen blok gevonden bij vers 14"), zonder de vraagtekst
  zelf: maximaal privacyveilig, maar te weinig houvast om gericht nieuwe kennisdocumenten te
  schrijven — je weet dan niet wát er precies ontbrak.
- **Elke vraag loggen**, ook als er wel passende kennisblokken gevonden werden: geeft een vollediger
  beeld van wat studenten bezighoudt, maar vergroot de hoeveelheid bewaarde vraagteksten zonder dat
  het iets toevoegt aan het doel (gaten vinden). Afgewezen: het log is bedoeld om de kennisbank aan
  te vullen, niet als algemeen gebruiksonderzoek.
- **Koppelen aan de gebruiker** (zoals het beveiligingslog dat wel doet): afgewezen, want dat raakt
  direct de bestaande toezegging dat gidsgesprekken privé blijven.

## Gevolgen

- Nieuwe tabel `kennis.VraagLog` (of een eigen app `vragenlog`): `vers` (code), `vraag` (tekst),
  `kennis_gevonden` (bool), `bij_vers_gevonden` (bool), `aangemaakt` (datum/tijd, zonder verdere
  precisie dan de dag — zo is ook via tijdstip geen koppeling aan één sessie te maken). Geen
  foreign key naar `Gebruiker`, geen IP, geen sessie-ID.
- Alleen de gevallen zonder passend kennisblok worden gelogd (optie C uit het eerdere voorstel),
  dus alleen de vragen die iets toevoegen aan het gat-overzicht.
- Wijziging in `app/gids/vraag.py`, in `_stel()`: direct na `zoek_kennis()`, vóór de aanroep van
  Mistral, een regel wegschrijven als `blokken` leeg is of geen enkel blok bij dit vers hoort.
- Overzicht voor Loes op `/leraar/kennis/` (waar nu al de documentenlijst staat, #63): een tweede
  tabblad "Onbeantwoorde vragen", gegroepeerd per vers, met een knop "markeer als verwerkt" zodra er
  een kennisdocument voor is geschreven (P18).
- Bewaartermijn zoals het beveiligingslog: 90 dagen, dan ruimt de nachtelijke opruimtaak het op
  (dezelfde timer als `ruim_tokens_op`, #112).
- De tip in de gids-toestemmingstekst ("typ geen namen of gezondheidsgegevens") blijft onverkort
  van belang: zonder gebruikerskoppeling is een vraag niet tot een persoon te herleiden, maar de
  tekst zelf wordt wel gelezen door Loes bij het aanvullen van de kennisbank. Vermeld dit expliciet
  in de toestemmingstekst (P14): "Vragen zonder passend antwoord worden, zonder jouw naam of
  account, bewaard om de kennisbank te verbeteren."
