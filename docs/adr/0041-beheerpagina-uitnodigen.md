# 0041. Beheerpagina: de beheerder nodigt studenten en leraren uit en regelt hun accounts

- **Status:** Voorgesteld (definitief met de PR van #166)
- **Datum:** 2026-12-10
- **Besloten door:** Loes
- **Wijzigt:** ADR 0035 en FR-ACC-10, voor de rol leraar

## Context

Een student meldt zich zelf aan. Een leraar ontstaat alleen via `manage.py zet_rol` op de server (ADR 0035, FR-ACC-10). Loes wil zelf accounts kunnen geven en regelen, voor studenten en voor leraren, zonder Claude op de server.

Het risico van leraren maken in de app gaat niet over de leraar zelf. Het gaat om iemand die het account van Loes in handen krijgt, bijvoorbeeld via een computer waarop ze ingelogd bleef. Die ziet via haar account al alles wat zij ziet. Met een eigen leraarsaccount houdt hij daarnaast een sleutel achter, die blijft werken als Loes uitlogt of haar wachtwoord wijzigt. Dat risico is klein: een nieuwe leraar ziet niets tot de beheerder hem studenten geeft, en moet eerst tweestapsverificatie aanzetten.

## Besluit

**Uitnodiging per mail.** De beheerder vult naam, e-mailadres, rol (student of leraar) en bij een student eventueel de leraar in. De uitgenodigde krijgt een link die 7 dagen werkt. Het account ontstaat pas als de uitgenodigde die link opent en zelf het volgende invult:

- een wachtwoord (een leraar minstens 16 tekens);
- hoe hij of zij bij ons kwam;
- 16 jaar of ouder;
- toestemming.

Het adres is daarmee bevestigd. De beheerder weet het wachtwoord nooit. Zo heeft elk account de eigen toestemming van de gebruiker (FR-ACC-02). De uitnodiging staat in een eigen tabel (`accounts.Uitnodiging`), niet als half account.

**Leraren via de beheerpagina, met een mail.** Bij elke nieuwe leraar krijgt de beheerder een mail; is zij het niet geweest, dan trekt ze de uitnodiging in. Een extra code bij het uitnodigen is niet nodig: inloggen als beheerder vraagt al een code.

**De beheerdersrol blijft op de server.** De pagina kan geen beheerder maken, wijzigen of verwijderen. `zet_rol` blijft de enige weg naar die rol.

**Verder op de beheerpagina:**

- naam wijzigen;
- e-mail wijzigen, via de bestaande link naar het nieuwe adres (FR-ACC-07);
- uitnodiging opnieuw sturen (de oude link vervalt) of intrekken; een uitnodiging met een fout trek je in en stuur je opnieuw;
- een leraar laten stoppen: de rol wordt student en de studenten gaan naar een gekozen leraar of naar de beheerder; elke sessie van de leraar vervalt;
- een account verwijderen na bevestiging, zoals bij FR-PRV-02. Studenten van een verwijderde leraar vallen onder de beheerder.

Elke handeling komt in het beveiligingslog, zonder e-mailadres.

## Overwogen alternatieven

- **Beheerder kiest een wachtwoord voor de student:** het wachtwoord moet dan worden doorgegeven, en de toestemming komt niet van de student zelf.
- **Een extra code bij het uitnodigen van een leraar:** extra stap; de mail geeft dezelfde waarschuwing achteraf.
- **Leraren blijven via de server:** veilig, maar Loes is dan voor elke leraar van Claude afhankelijk.

## Gevolgen

- FR-ACC-10 is aangepast; FR-LER-09 tot en met FR-LER-12 zijn nieuw (E1).
- Nieuw model `accounts.Uitnodiging`, nieuwe routes onder `/leraar/beheer/` en `/uitnodiging/<token>/` (E7).
- Twee nieuwe mails: `uitnodiging` en `leraar_uitgenodigd`.
- Zelf aanmelden blijft zoals het is.
