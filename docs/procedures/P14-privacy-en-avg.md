# P14 — Privacy en AVG

**Doel:** de AVG-verplichtingen zijn vooraf geregeld en elk verzoek of incident wordt op dezelfde manier afgehandeld.
**Verwerkingsverantwoordelijke:** Loes, onder haar eigen naam · **Uitvoerder:** Claude (voorbereiding) · **Hoort bij:** ADR 0008, 0016

> Dit is geen juridisch advies. Laat de privacyverklaring en dit document vóór livegang toetsen.

## A. Documenten die vóór livegang klaar moeten zijn

| Document | Waar | Toelichting |
| --- | --- | --- |
| Privacyverklaring | In de app (openbaar) | Geschreven door Claude in stap 10; volledige naam van Loes uit `.env`, contactadres `info@hanumanchalisa.nl`. Goedgekeurd door Loes op 2026-12-10, samen met de voorwaarden en de toegankelijkheidsverklaring (#52). Bij een belangrijke wijziging krijgt `PRIVACY_VERSIE` een nieuwe datum |
| Verwerkingsregister | `docs/privacy/verwerkingsregister.md` | Verplicht omdat er bijzondere persoonsgegevens (geloofsovertuiging) verwerkt kunnen worden |
| DPIA-toets | `docs/privacy/dpia-toets.md` | Beoordeling of een volledige DPIA nodig is; zo ja, die uitvoeren |
| Verwerkersovereenkomsten | `docs/privacy/verwerkers.md` (lijst + datum, geen contracten in de repo) | OVH, Brevo, Mistral, de uptime-dienst, de back-upopslag |
| Toestemmingsteksten | In de app | Aanmelden (algemeen) en AI-gids (apart); versienummer per tekst |
| Datalekregister | `docs/privacy/datalekregister.md` | Verplicht: álle datalekken, ook als ze niet gemeld hoeven te worden |

### Verwerkingsregister — per verwerking vastleggen

Doel · categorieën gegevens · categorieën betrokkenen · grondslag (toestemming) · ontvangers/verwerkers · doorgifte buiten de EU (nee; controleren bij elke verwerker) · bewaartermijn · beveiligingsmaatregelen.
Verwerkingen: account en inloggen · leerpad en voortgang · reflecties en delen met leraar · AI-gids · e-mail · feedback · back-ups · bewaking.

## B. Verzoeken van studenten

Studenten kunnen veel zelf in **Mijn account** (gegevens downloaden, account verwijderen, toestemming AI-gids intrekken). Voor andere verzoeken (inzage, correctie, bezwaar, vragen) mailen zij naar info@hanumanchalisa.nl.

1. **Ontvangen:** datum noteren in `docs/privacy/verzoeken.md` (alleen datum, soort, status — geen inhoud).
2. **Identiteit nagaan:** het verzoek moet komen van het e-mailadres van het account, of de student bevestigt via een link naar dat adres.
3. **Uitvoeren** binnen **één maand** (wettelijke termijn).
4. **Bevestigen** aan de student wat er gedaan is.
5. **Afsluiten** in het overzicht.

Bij verwijdering: ook de back-uptermijn noemen (maximaal 30 dagen, P11).

## C. Datalek

Een datalek is elke inbreuk waarbij persoonsgegevens verloren gaan, of door onbevoegden gezien of gewijzigd kunnen worden — bijvoorbeeld een student die reflecties van een ander kan zien, een gestolen laptop met een database-dump, of een gelekte sleutel.

1. **Direct dichten:** probleem stoppen (onderhoudsmodus, terugdraaien, sleutels vervangen — P08, P10, P12).
2. **Vastleggen** in het datalekregister: wat, wanneer ontdekt, welke gegevens, hoeveel studenten, oorzaak, genomen maatregelen.
3. **Risico inschatten:** kan dit nadelige gevolgen hebben voor studenten? Let op: reflecties kunnen over geloofsbeleving gaan (bijzondere gegevens), dus snel "ja".
4. **Melden bij de Autoriteit Persoonsgegevens** binnen **72 uur na ontdekking**, tenzij het lek waarschijnlijk geen risico oplevert. Twijfel = melden.
5. **Studenten informeren** als het risico hoog is: wat er gebeurd is, wat het betekent, wat zij kunnen doen.
6. **Leren:** storingsverslag (P12) en maatregelen tegen herhaling.

## D. Jaarlijks

- Privacyverklaring, register en verwerkerslijst nalopen.
- Nagaan of verwerkers nog in de EU verwerken en of hun voorwaarden zijn veranderd (in het bijzonder Mistral: geen gebruik van API-gegevens voor training).
