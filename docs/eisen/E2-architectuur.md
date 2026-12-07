# E2 — Architectuur: backend en frontend

Hoe de app technisch in elkaar zit, zodat backend en frontend op elkaar aansluiten. Besluiten met hun waarom staan in de ADR's die bij elk onderdeel staan.

## 1. Hoe de frontend is bepaald

De frontend volgt uit drie eisen die al vastlagen: **veilig** (bijzondere persoonsgegevens, ASVS niveau 2), **toegankelijk** (WCAG 2.1 AA) en **onderhoudbaar door één eigenaar zonder programmeerervaring**, met Claude als bouwer. Daarom maakt de server de pagina's (Django-templates), en voegt HTMX alleen daar interactie toe waar dat de ervaring echt verbetert (laag openen, reflectie opslaan, gidsvraag). Er is geen aparte JavaScript-app en geen aparte API. → **ADR 0018**

| Gevolg | Waarom goed voor deze app |
| --- | --- |
| Eén codebasis, één taal (Python) voor alle logica | Minder om te onderhouden en te reviewen |
| Inloggen en rechten op één plek (Django-sessies) | Geen tokens in de browser; minder aanvalsoppervlak |
| Pagina's werken ook zonder JavaScript (basisfuncties) | Robuust en toegankelijk |
| Geen build-stap met Node.js | Minder afhankelijkheden, minder updates |

## 2. Overzicht

```
Browser ──https──▶ Caddy ──▶ Django-app (Gunicorn) ──▶ PostgreSQL
                                   │
                                   ├──▶ Brevo (SMTP)      e-mail
                                   └──▶ Mistral (EU)      AI-gids, moderatie, embeddings
Timers op de server ──▶ Django-beheercommando's, back-up en bewaking (ADR 0031–0033)
```

Alles draait in Docker Compose (ADR 0005). Test en productie zijn identiek opgebouwd, met eigen database en eigen geheimen.

## 3. Backend

**Versies (ADR 0022):** Python 3.13 · Django 5.2 LTS (overstap naar Django 6.2 LTS gepland na de release in april 2027) · PostgreSQL 17 · Gunicorn. Exacte versies vastgezet in `requirements.txt` met hashes.

**Opbouw: modulaire monoliet (ADR 0019).** Eén Django-project met afgebakende apps; elke app heeft één verantwoordelijkheid.

| App | Verantwoordelijk voor | Eisen |
| --- | --- | --- |
| `accounts` | Gebruiker, aanmelden, bevestigen, inloggen, tweestapsverificatie, toestemmingen | ACC |
| `inhoud` | Vers, laag, woordenlijst, oefenvraag; import/export van de skill | VRS, WRD, INH |
| `leerpad` | Stations, voortgang, vers van de dag | PAD, VRS-03 |
| `reflecties` | Reflecties en delen | REF |
| `oefenen` | Oefenresultaten | OEF |
| `reciteren` | Reciteerlogboek, leerschema | REC |
| `gids` | AI-gids: toestemming, limiet, gesprekken, Mistral-koppeling | GDS |
| `kennis` | Kennisbank: documenten uit `kennis/`, blokken met vectoren (pgvector), verbanden, zoeken op betekenis | KEN (ADR 0027) |
| `begeleiding` | Opdrachten, feedback van leraar, leraarsnotities, berichten | OPD, LER |
| `feedback` | Feedback van studenten | FBK |
| `privacy` | Gegevens downloaden, verwijderen, inactiviteit, verwijderlijst | PRV |
| `meldingen` | E-mailwachtrij en sjablonen | MAIL |
| `kern` | Gedeelde onderdelen: rechtencontrole, logboek, beveiligingsheaders, gezondheidscheck | OPN-04 |

**Lagen binnen elke app**

| Laag | Bevat | Regel |
| --- | --- | --- |
| `models.py` | Datamodel | Geen bedrijfslogica behalve eenvoudige eigenschappen |
| `services.py` | Alle bedrijfslogica en rechtencontrole | Elke actie die gegevens leest of wijzigt gaat via een service; services krijgen de ingelogde gebruiker mee |
| `selectors.py` | Leesvragen ("haal de reflecties van deze student") | Filteren op eigenaar gebeurt hier, altijd |
| `views.py` | Verzoek ontvangen, service aanroepen, template teruggeven | Dun: geen logica, geen directe databasevragen |
| `forms.py` | Invoercontrole | Alle invoer via een formulier |
| `templates/` | HTML | Geen logica behalve weergave |
| `tests/` | Tests per laag | Zie E5 |

**Rechten:** één centrale manier van controleren (`kern.rechten`): elke view is standaard dicht; open alleen met expliciete regel (bijv. "ingelogd en bevestigd", "leraar"). Toegang tot een object (reflectie, gesprek) wordt in de selector op eigenaar gefilterd, zodat "niet van jou" hetzelfde is als "bestaat niet" (404).

**Achtergrondtaken (ADR 0019, 0033):** geen aparte takenserver en geen cron-container. Systemd-timers op de server starten Django-beheercommando's in de draaiende app-container: mailwachtrij (elke minuut), inactieve accounts (dagelijks), opschonen verlopen links (dagelijks). Back-up (P11) en bewaking (P12) hebben elk een eigen timer.

**AI-gids:** de `gids`-service stelt de opdracht samen (vaste systeemopdracht + inhoud van het vers + de best passende kennisblokken uit `kennis` + vraag), roept Mistral aan met een time-out (30 s), slaat vraag en antwoord op en telt het gebruik. De sleutel komt uit de omgeving. Antwoorden worden als platte tekst opgeslagen en getoond.

## 4. Frontend

| Onderdeel | Keuze |
| --- | --- |
| Pagina's | Django-templates met een basissjabloon (kop, navigatie, voettekst) en herbruikbare delen (`includes/`) |
| Interactie | HTMX, zelf gehost (geen CDN), vaste versie; gebruikt voor: laag openen en als gelezen markeren, reflectie opslaan, delen aan/uit, gidsvraag stellen, oefenvraag beantwoorden, leerkaart omdraaien |
| Overig JavaScript | Alleen klein, eigen JavaScript in losse bestanden waar HTMX niet volstaat (meezingmodus); geen inline scripts (CSP, E4) |
| Zonder JavaScript | Lezen, navigeren, reflectie opslaan en inloggen werken ook zonder JavaScript |
| CSS | Eigen CSS met ontwerptokens (CSS-variabelen voor kleuren, letters, ruimte) uit ADR 0015; geen CSS-framework, geen build-stap |
| Lettertypen | Zelf gehost: een warme schreefletter voor tekst en koppen, Noto Serif Devanagari voor Devanagari (open licentie) |
| Ornamenten | Eigen SVG's (stralenkrans, lotus, randen), als decoratie gemarkeerd |
| Responsief | Eerst ontworpen voor de telefoon, schaalt naar tablet en computer |
| Formulieren | Server-side gecontroleerd; foutmelding bij het veld, in tekst |
| Taal | Alle teksten via Django-vertaling (`gettext`), nu alleen Nederlands (ADR 0021) |

**URL-structuur (Nederlands, leesbaar):** `/`, `/aanmelden/`, `/inloggen/`, `/pad/`, `/pad/station/2/`, `/vers/18/`, `/vers/18/gids/`, `/reflecties/`, `/oefenen/station/2/`, `/woordenlijst/`, `/reciteren/`, `/berichten/`, `/account/`, `/leraar/…`, `/beheer/…` (beheerscherm op niet-standaard adres).

**Hoe backend en frontend op elkaar aansluiten:** een HTMX-verzoek gaat naar dezelfde view als een gewone pagina; de view geeft bij een HTMX-verzoek alleen het gewijzigde deel terug (bijv. de lijst reflecties), anders de hele pagina. Zo is er één bron van waarheid en werkt de pagina met en zonder JavaScript.

## 5. Gegevens

Het datamodel uit de blauwdruk (12 tabellen) is leidend; uitwerking per app in `models.py`. Aanvullend:
- Elke tabel met gegevens van een student heeft een verwijzing naar die student met "verwijderen bij verwijderen account".
- Tijden in UTC opgeslagen, getoond in Nederlandse tijd.
- Geen persoonsgegevens in URL's (wel volgnummers of willekeurige kenmerken).

## 6. Omgevingen

| Omgeving | Doel | Gegevens |
| --- | --- | --- |
| Ontwikkeling (Claude) | Bouwen en testen | Alleen verzonnen testgegevens |
| Test (test.hanumanchalisa.nl) | Claude test elke stap (ADR 0036) | Alleen testaccounts |
| Productie (hanumanchalisa.nl) | Studenten | Echte gegevens; niemand kopieert die naar test of ontwikkeling |
