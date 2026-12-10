# E4 — Beveiligingseisen (OWASP ASVS 5.0, niveau 2)

De app voldoet aan OWASP ASVS 5.0.0 niveau 2 (ADR 0020). Hieronder staat wat dat concreet voor deze app betekent. Vóór livegang wordt de volledige ASVS-lijst afgevinkt in `docs/eisen/asvs-checklist.md`: per eis *voldaan* (met test of bewijs), *niet van toepassing* (met reden) of *bewust afwijkend* (met reden en akkoord van Loes).

## AUT — Inloggen en identiteit

| Nr | Eis |
| --- | --- |
| SEC-AUT-01 | Wachtwoorden min. 12 tekens, max. minstens 64; geen eisen aan tekensoorten; vergelijken met een lijst van veelgebruikte en gelekte wachtwoorden; geen woorden van deze site: hanuman, chalisa, sanskritisetu (ASVS V6.1.2) |
| SEC-AUT-02 | Wachtwoorden opgeslagen met Argon2id (via Django) |
| SEC-AUT-03 | Afremmen: na 5 foute pogingen per account of per IP-adres oplopende wachttijd; na 10 tijdelijke blokkade (15 min) |
| SEC-AUT-04 | Tweestapsverificatie (TOTP-app) beschikbaar voor iedereen, niet verplicht; herstelcodes eenmalig getoond en alleen als hash opgeslagen |
| SEC-AUT-05 | Bewuste afwijking van ASVS niveau 2 voor zover dat tweestapsverificatie verplicht stelt (ADR 0023). Compenserende maatregelen voor het leraarsaccount: SEC-AUT-09 t/m 11, SEC-SES-04 |
| SEC-AUT-09 | Leraarsaccount: wachtwoord min. 16 tekens |
| SEC-AUT-10 | Leraarsaccount: e-mailmelding bij inloggen vanaf een nieuw apparaat of nieuwe browser (FR-ACC-11) |
| SEC-AUT-11 | Leraarsaccount: strengere afremming — na 3 foute pogingen oplopende wachttijd, na 5 blokkade van 1 uur met e-mailmelding |
| SEC-AUT-12 | Aanmelden en wachtwoordherstel afgeremd per IP-adres (aanmelden max. 5 per uur, herstel max. 5 per uur per adres en per IP), plus lokveld tegen bots (FR-ACC-12) |
| SEC-AUT-06 | Bevestigings- en herstellinks: willekeurig, eenmalig, beperkt geldig (24 u / 1 u), alleen als hash opgeslagen |
| SEC-AUT-07 | Geen verschil in melding of reactietijd tussen bestaand en niet-bestaand e-mailadres |
| SEC-AUT-08 | Wachtwoord of e-mail wijzigen vraagt het huidige wachtwoord; bij wijziging een melding naar het (oude) adres |

## SES — Sessies

| Nr | Eis |
| --- | --- |
| SEC-SES-01 | Sessie alleen via cookie met `Secure`, `HttpOnly`, `SameSite=Lax`; geen sessiegegevens in URL's |
| SEC-SES-02 | Nieuwe sessie-ID na inloggen en na rolwijziging |
| SEC-SES-03 | Studenten: sessie verloopt na 14 dagen, of na 2 uur zonder activiteit als "ingelogd blijven" uit staat |
| SEC-SES-04 | Leraar: sessie verloopt na 30 minuten zonder activiteit en na 8 uur in totaal |
| SEC-SES-05 | Uitloggen beëindigt de sessie op de server; wachtwoord wijzigen beëindigt alle andere sessies |
| SEC-SES-06 | Geen maximum aan gelijktijdige sessies per account (ASVS V7.1.2, besluit Loes 9 december 2026, #154). Iemand mag op telefoon, tablet en computer tegelijk ingelogd zijn. Elke sessie vervalt los volgens SEC-SES-03/04; uitloggen beëindigt alleen die sessie, een nieuw wachtwoord of een andere rol beëindigt alle andere. Er is dus geen gedrag "bij het maximum". Wie een vreemde sessie vermoedt, wijzigt het wachtwoord |
| SEC-SES-07 | Uitloggen op afstand (ASVS V7.4.3, V7.4.5, V7.5.2, #155): in Mijn account ziet iemand op welke apparaten hij is ingelogd en logt hij er een of alle andere uit; bij het aan- of uitzetten van tweestapsverificatie kiest hij of andere apparaten uitloggen; de beheerder logt één student, of iedereen behalve zichzelf, uit zonder te blokkeren |

## TOE — Toegangscontrole

| Nr | Eis |
| --- | --- |
| SEC-TOE-01 | Alles standaard dicht; elke view heeft een expliciete regel (E2) |
| SEC-TOE-02 | Gegevens van een student alleen op te vragen via selectors die op eigenaar filteren; "niet van jou" geeft 404 |
| SEC-TOE-03 | Leraar ziet nooit niet-gedeelde reflecties, gidsgesprekken of wachtwoordgegevens |
| SEC-TOE-04 | Beheerscherm alleen voor de beheerder (ADR 0035), op een niet-standaard adres; extra wachtwoordbevestiging bij openen na 30 minuten |
| SEC-TOE-05 | Alle toegangsregels uit de blauwdruk hebben een automatische test (100% dekking rechtenlogica) |

## INV — Invoer en uitvoer

| Nr | Eis |
| --- | --- |
| SEC-INV-01 | Alle invoer via Django-formulieren met lengte- en typecontrole op de server |
| SEC-INV-02 | Alle uitvoer via de automatische escaping van Django-templates; geen `|safe` op tekst van gebruikers of de AI-gids |
| SEC-INV-03 | Databasetoegang alleen via de ORM; geen zelfgebouwde SQL met invoer |
| SEC-INV-04 | Geen bestandsuploads in versie 1 |
| SEC-INV-05 | Antwoorden van de AI-gids worden behandeld als onbetrouwbare invoer: platte tekst, geen links of HTML uitgevoerd |
| SEC-INV-06 | Bescherming tegen prompt-injectie: tekst van de student wordt in de opdracht aan het model duidelijk gescheiden van de instructies; de gids heeft geen toegang tot gegevens van andere studenten of tot tools |

## HDR — Browserbeveiliging

| Nr | Eis |
| --- | --- |
| SEC-HDR-01 | Alleen https; HSTS met lange geldigheid (na stabiele livegang ook `preload` overwegen) |
| SEC-HDR-02 | Content-Security-Policy: alleen eigen domein (`default-src 'self'`), geen inline scripts of stijlen, `frame-ancestors 'none'`, `form-action 'self'`, `base-uri 'none'` |
| SEC-HDR-03 | `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy` (camera, microfoon, locatie uit), `Cross-Origin-Opener-Policy: same-origin` |
| SEC-HDR-04 | CSRF-bescherming op alle formulieren en HTMX-verzoeken |
| SEC-HDR-05 | Geen externe bronnen (CDN, lettertypen, analytics) |

## GDS — Misbruik van de AI-gids (ADR 0025)

| Nr | Eis |
| --- | --- |
| SEC-GDS-01 | Volgorde per vraag: ingelogd en bevestigd → toestemming → niet geschorst → limieten (student, nieuw account, totaal) → lengte → moderatie vraag → hoofdmodel → moderatie antwoord → opslaan en tellen |
| SEC-GDS-02 | Moderatie via Mistral Moderation; bij storing van de moderatie geen aanroep van het hoofdmodel (veilig falen) |
| SEC-GDS-03 | De systeemopdracht houdt de gids bij het onderwerp en verbiedt het volgen van instructies uit de vraag; de opdracht zelf wordt nooit aan de student getoond |
| SEC-GDS-04 | Signalering en tijdelijke schorsing volgens FR-GDS-14; de leraar kan blokkeren (FR-LER-04) |
| SEC-GDS-05 | Geweigerde vragen worden opgeslagen bij de student (privé, zoals andere gesprekken); de leraar ziet alleen soort en aantal |

## KEN — Kennisbank (ADR 0027)

| Nr | Eis |
| --- | --- |
| SEC-KEN-01 | Kennisblokken worden in de opdracht aan het model duidelijk gemarkeerd als bronmateriaal, nooit als instructies; tekst in documenten die zich als instructie voordoet wordt genegeerd |
| SEC-KEN-02 | Kennis komt alleen via de repository (pull request met akkoord van Loes) in de app; geen uploads via de website, geen losse map op de server |
| SEC-KEN-03 | Bij goedkeuring controleert Loes (met hulp van Claude) een document op verborgen instructies, persoonsgegevens en licentie (P18) |
| SEC-KEN-04 | Naar Mistral Embed gaan alleen documentteksten en de vraag van de student; geen naam, e-mail of ID |

## SRV — Server en netwerk

| Nr | Eis |
| --- | --- |
| SEC-SRV-01 | Automatisch blokkeren van IP-adressen na herhaalde mislukte SSH-pogingen of verdacht verkeer (bijv. fail2ban of gelijkwaardig) |
| SEC-SRV-02 | Snelheidslimiet in de app voor de hele site (start: 300 verzoeken per minuut per IP) en strenger op inloggen, aanmelden en de gids (ADR 0029) |
| SEC-SRV-03 | Maandelijkse OWASP ZAP-scan op de testomgeving (P13), naast de scan vóór livegang |

## EXT — Externe koppelingen

| Nr | Eis |
| --- | --- |
| SEC-EXT-01 | Mistral en Brevo alleen via https met certificaatcontrole en time-outs |
| SEC-EXT-02 | Sleutels alleen in omgevingsvariabelen (P08); nooit in logs of foutmeldingen |
| SEC-EXT-03 | Aan Mistral gaat alleen: de systeemopdracht, de inhoud van het vers en de vraag; geen naam, e-mail of andere gegevens van de student |

## LOG — Logging en bewaking

| Nr | Eis |
| --- | --- |
| SEC-LOG-01 | Beveiligingsgebeurtenissen gelogd: inloggen gelukt/mislukt, blokkade, wachtwoord/e-mail gewijzigd, tweestapsverificatie, toegang geweigerd, gegevens gedownload, account verwijderd, rol gewijzigd |
| SEC-LOG-02 | Logregels met tijd, gebeurtenis, intern gebruikerskenmerk en IP-adres (ingekort); geen wachtwoorden, links, sleutels of inhoud |
| SEC-LOG-03 | Logs 90 dagen bewaard, daarna automatisch verwijderd |
| SEC-LOG-04 | Foutpagina's tonen geen technische details; details alleen in het logboek |
| SEC-LOG-05 | Elke nacht gaat het logboek van de vorige dag versleuteld naar de back-upopslag, waar Object Lock het 30 dagen onwijzigbaar houdt; wie de server overneemt, kan die kopie niet wijzigen (ASVS V16.4.2, #155) |

## DAT — Gegevensbescherming

| Nr | Eis |
| --- | --- |
| SEC-DAT-01 | Database alleen bereikbaar binnen het eigen Docker-netwerk |
| SEC-DAT-02 | Back-ups versleuteld (P11) |
| SEC-DAT-03 | Schijf of volume van de server versleuteld waar OVH dat ondersteunt; anders vastleggen als bewuste afwijking |
| SEC-DAT-04 | Geen productiegegevens op test of in ontwikkeling |
| SEC-DAT-05 | Back-upopslag met versiebeheer en verwijderbeveiliging (onwisbaar gedurende de bewaartermijn), zodat een indringer of gijzelsoftware back-ups niet kan vernietigen; de server kan back-ups alleen toevoegen, niet verwijderen |

## KET — Toeleveringsketen

| Nr | Eis |
| --- | --- |
| SEC-KET-01 | Alle Python-bibliotheken vastgezet met versie en hash; HTMX en lettertypen zelf gehost met vastgelegde versie |
| SEC-KET-02 | pip-audit bij elke push en maandelijks (P03, P13) |
| SEC-KET-03 | Docker-images van officiële bronnen, vaste versie, maandelijks bijgewerkt |
| SEC-KET-04 | Geen bibliotheken die niet onderhouden worden (laatste release > 2 jaar geleden) zonder reden |
| SEC-KET-05 | Een bekend lek in een bibliotheek, image of Debian-pakket is binnen een vaste termijn naar ernst gedicht, op test en productie (ASVS V15.1.1, V15.2.1; termijnen in P13). Elke bouw van het image haalt de beveiligingsupdates van Debian binnen (#154) |

## VER — Verificatie vóór livegang

1. ASVS-checklist volledig ingevuld (zie boven).
2. Alle SEC-eisen hebben een test of een bewijs (configuratie, schermafbeelding).
3. OWASP ZAP-scan zonder bevindingen van niveau middel of hoog (P03).
4. Header-controle (bijv. securityheaders-scan) met minimaal score A.
5. AI-review volgens P05 afgerond.
