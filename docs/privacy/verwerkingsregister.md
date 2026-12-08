# Verwerkingsregister hanumanchalisa.nl

Register van verwerkingsactiviteiten (AVG artikel 30), volgens P14 A. Verplicht, omdat reflecties en vragen aan de gids iets kunnen zeggen over iemands geloof: een bijzonder persoonsgegeven (artikel 9).

> Dit is geen juridisch advies. Concept door Claude (#53); Loes controleert, en laat het samen met de privacyverklaring toetsen vóór livegang.

**Verwerkingsverantwoordelijke:** Loes, onder haar eigen naam (ADR 0008). Contact: info@hanumanchalisa.nl.
**Laatst bijgewerkt:** 8 december 2026. Jaarlijks nalopen (P14 D), en bij elke nieuwe verwerking of verwerker.

## Voor alle verwerkingen

| Onderdeel | Wat |
| --- | --- |
| Betrokkenen | Studenten (16 jaar of ouder, FR-ACC-02), leraren en de beheerder. Bezoekers zonder account alleen in het logboek (ingekort IP-adres) |
| Grondslag | Uitdrukkelijke toestemming bij het aanmelden (artikel 6 lid 1a en artikel 9 lid 2a), met datum en versie van de privacyverklaring. Voor de gids een aparte toestemming. Beveiliging en bewaking: gerechtvaardigd belang (artikel 6 lid 1f), want zonder beveiliging is de app niet veilig te gebruiken |
| Doorgifte buiten de EU | Nee. Alle verwerkers verwerken in de EU (zie `verwerkers.md`) |
| Beveiliging (algemeen) | Https met beveiligingsheaders en CSP; wachtwoorden met Argon2id; tweestapsverificatie verplicht voor leraren (ADR 0035), een keuze voor de beheerder en studenten (ADR 0023); afremmen bij foute pogingen; rechten per scherm op de server (ADR 0007); eigen containers, gescheiden van Kindstem; geheimen alleen in `.env` op de server (P08); back-ups versleuteld met age (ADR 0031); logboek zonder e-mailadressen, links of volledige IP-adressen (ADR 0032) |
| Verwijderen | Een student verwijdert het eigen account in Mijn account: alles gaat direct weg, ook mails in de wachtrij en sessies (FR-PRV-02). In back-ups staat het nog hooguit 30 dagen (P11) |

## Verwerkingen

### 1. Account en inloggen

| Onderdeel | Wat |
| --- | --- |
| Doel | Een persoonlijk account, zodat de student kan leren en de leraar kan begeleiden |
| Gegevens | Naam, e-mailadres, hoe de student de app vond, bevestiging van leeftijd (16+), datum en versie van de toestemming, wachtwoord (alleen als hash), laatste keer ingelogd en actief, rol, leraar. Bij tweestapsverificatie: de sleutel en herstelcodes. Bij leraren: een hash van bekende apparaten |
| Ontvangers | De eigen leraar en de beheerder zien naam en e-mailadres. Verwerker: OVH (hosting) |
| Bewaartermijn | Tot de student het account verwijdert. Na 12 maanden zonder inloggen een mail, na nog een maand automatisch verwijderd (FR-PRV-03). Sessies 14 dagen; links (bevestigen, wachtwoord herstellen) worden na gebruik of verlopen elke nacht opgeruimd |

### 2. Leerpad, voortgang, oefenen en reciteren

| Onderdeel | Wat |
| --- | --- |
| Doel | De student laten zien waar die staat en de leraar laten begeleiden |
| Gegevens | Gelezen lagen, afgeronde verzen, oefenpogingen en antwoorden, leerkaarten, reciteerlogboek (datum, aantal, eigen notitie) |
| Ontvangers | De eigen leraar en de beheerder. Verwerker: OVH |
| Bewaartermijn | Zolang het account bestaat |

### 3. Reflecties, delen met de leraar, opdrachten en notities

| Onderdeel | Wat |
| --- | --- |
| Doel | De student schrijft over een vers; de leraar begeleidt met opdrachten, reacties en notities |
| Gegevens | Reflecties (kunnen over geloofsbeleving gaan: bijzonder persoonsgegeven), of en wanneer een reflectie gedeeld is, reacties van de leraar, opdrachten, notities van de leraar over de student |
| Ontvangers | Een reflectie is privé. Alleen een gedeelde reflectie lezen de eigen leraar en de beheerder; delen kan per reflectie en is in te trekken. Notities zien de leraar en de beheerder; de student ziet ze in Mijn gegevens (#148). Verwerker: OVH |
| Bewaartermijn | Zolang het account bestaat |

### 4. AI-gids

| Onderdeel | Wat |
| --- | --- |
| Doel | De student kan bij elk vers vragen stellen over de Chalisa (ADR 0016) |
| Gegevens | Vragen en antwoorden per vers, het aantal vragen per dag, geweigerde vragen met alleen de soort (FR-GDS-12, FR-GDS-14) |
| Grondslag | Aparte toestemming bij het eerste gebruik, in te trekken in Mijn account; dan kunnen ook de gesprekken weg (FR-PRV-04) |
| Ontvangers | Alleen de student ziet de gesprekken. Na drie geweigerde vragen in 24 uur krijgen de eigen leraar en de beheerder een melding met alleen soort en aantal. Verwerkers: Mistral (de vraag met de tekst van het vers, en de controle op inhoud) en OVH |
| Bewaartermijn | Bij OVH tot de student de gesprekken of het account verwijdert. Bij Mistral volgens de verwerkersovereenkomst (nagaan: niet gebruikt voor training, zie `verwerkers.md`) |
| Extra maatregel | In de gids de tip om geen namen of gezondheidsgegevens te typen (FR-GDS-08); daglimiet per student |

### 5. E-mail

| Onderdeel | Wat |
| --- | --- |
| Doel | Bevestigen, wachtwoord herstellen, meldingen (nieuwe opdracht, reactie, gedeelde reflectie, feedback, waarschuwing bij inactiviteit) |
| Gegevens | E-mailadres, naam, een link. Nooit de tekst van een reflectie, gesprek of feedback (FR-MAIL-03) |
| Ontvangers | Verwerker: Brevo (verzenden) |
| Bewaartermijn | In de wachtrij: tekst en HTML (bij een melding aan de leraar met de naam van de student) gewist na verzenden of opgeven. Daarna blijven alleen adres, soort mail en vast onderwerp, 30 dagen. De bevestigingsmail noemt geen naam (#55). Bij Brevo volgens de verwerkersovereenkomst |

### 6. Feedback

| Onderdeel | Wat |
| --- | --- |
| Doel | De student meldt iets over een vers of de app; de leraar verwerkt het |
| Gegevens | Tekst van de feedback, vers, status, notitie van de leraar |
| Ontvangers | De eigen leraar en de beheerder. Verwerker: OVH |
| Bewaartermijn | Zolang het account bestaat |

### 7. Beveiliging en bewaking

| Onderdeel | Wat |
| --- | --- |
| Doel | Misbruik tegengaan en storingen snel zien |
| Gegevens | Beveiligingslog (gebeurtenis, intern gebruikerskenmerk, ingekort IP-adres). Logboek van de app (verzoeknummer, routepatroon, intern kenmerk, ingekort IP-adres; geen e-mailadressen, links of fouttekst). Tellers tegen misbruik (snelheidslimiet, afremmen bij foute pogingen): volledig IP-adres of een hash van het e-mailadres (het adres zelf niet, #55), alleen zolang de teller loopt |
| Ontvangers | De beheerder. Better Stack krijgt alleen of de site en de taken werken, geen persoonsgegevens |
| Bewaartermijn | Beveiligingslog 90 dagen; logboek 90 dagen; snelheidsteller enkele minuten (ADR 0037). Afremmen: na de blokkade (hooguit een uur) telt de regel niet meer; verlopen regels verdwijnen elke nacht uit de cachetabel (`ruim_tokens_op`, #55). Bij het verwijderen van een account blijven de regels in het beveiligingslog, zonder koppeling aan de persoon |

### 8. Back-ups

| Onderdeel | Wat |
| --- | --- |
| Doel | Gegevens terugzetten na een storing (P11) |
| Gegevens | Een volledige kopie van de database, versleuteld met age |
| Ontvangers | Verwerker: OVH Object Storage (Frankfurt) |
| Bewaartermijn | 30 dagen (Object Lock); kopieën op de server 7 dagen. Een lijst met alleen intern kenmerk en datum zorgt dat verwijderde accounts na een herstel opnieuw verwijderd worden (FR-PRV-05) |
