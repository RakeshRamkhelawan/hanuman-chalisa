# E7 — Technische specificatie

De technische invulling van E1–E6 en E8, tot op het niveau waarop gebouwd wordt. Waar een exacte versie of instelling pas bij het inrichten vast te stellen is, staat dat erbij met de bouwstap; die wordt dan in dit document bijgewerkt (P06).

## 1. Server en runtime

| Onderdeel | Eis |
| --- | --- |
| Server | Bestaande OVH-VPS, naast Kindstem (ADR 0005) |
| Besturingssysteem | Ubuntu 26.04 LTS, zoals op de server (inventarisatie #6, `docs/server.md`); automatische beveiligingsupdates staan aan |
| Budget voor deze app | App ≤ 512 MB geheugen, database ≤ 512 MB, cron ≤ 128 MB; schijf ≤ 10 GB incl. 7 dagen lokale back-ups |
| Minimum vrij op de server | Na inrichting nog ≥ 25% geheugen en ≥ 20% schijf vrij; anders eerst overleg met Loes (P07) |
| Container-runtime | Docker Engine + Docker Compose v2 |
| Webserver | Caddy (vóór de app; regelt https). De gedeelde Caddy-container van Forgejo/Kindstem (besluit #7, `docs/server.md`) |
| App-server | Gunicorn, 2 werkprocessen × 8 threads: een gidsvraag wacht tot een halve minuut op Mistral en houdt zolang een thread bezet (review #55). Time-out 60 s (AI-gids 30 s + marge) |
| Python | 3.13 (ADR 0022) |
| Database | PostgreSQL 17 met de extensie pgvector (officieel pgvector-image of postgres:17 met pgvector), eigen container, eigen volume, alleen intern netwerk |
| Serverbescherming | fail2ban (of gelijkwaardig) voor SSH en Caddy-logs; snelheidslimieten in de app (SEC-SRV-02, ADR 0029) |

## 2. Docker Compose-opbouw

Per omgeving (`test`, `prod`) een eigen Compose-project in `/srv/hanumanchalisa/<omgeving>/`:

| Dienst | Image | Taak | Netwerk | Volume |
| --- | --- | --- | --- | --- |
| `app` | eigen image (Python 3.13-slim, niet-root gebruiker) | Django + Gunicorn | `intern`, `web` | `static` (alleen-lezen voor Caddy) |
| `db` | pgvector/pgvector op PostgreSQL 17 (vaste versie) | Database met vectorzoeken | `intern` | `pgdata` |
| `uit` | nginx (vaste versie) | De enige weg naar buiten: alleen naar Mistral, Brevo, Better Stack en de opslag bij OVH (ADR 0038) | `intern`, `uitgaand` | — |
| `cron` | zelfde image als `app` | Beheercommando's volgens schema (§10) | `intern` | — |

- Caddy (één voor de hele server) praat via het netwerk `web` met `app`; `db` is nooit op `web`. Op de OVH-server is `web` het afgesloten netwerk `hanumanchalisa-web`, met alleen de gedeelde Caddy en de apps van deze site (ADR 0038, `docs/server.md`). `intern` is ook afgesloten: app, back-up en bewaking komen alleen via `uit` naar buiten. De app logt in de database in als `hanuman_app`, niet als superuser.
- Containers draaien als niet-root, met alleen-lezen bestandssysteem waar mogelijk, en herstarten automatisch.
- Gezondheidscheck in Compose op `/gezond`.
- Image wordt op de server gebouwd vanaf een Git-tag (P10); geen images van derden behalve de officiële basisimages.

## 3. Bibliotheken

Alleen wat nodig is (NFR-ONH-04). Exacte versies en hashes in `requirements.txt` / `requirements-dev.txt` (pip-tools), vastgesteld in bouwstap 3; per bibliotheek in stap 3 controleren: ondersteunt Django 5.2 en Python 3.13, actief onderhouden, toegestane licentie.

**Productie**

| Bibliotheek | Waarvoor | Eis |
| --- | --- | --- |
| Django 5.2 LTS | Framework | — |
| psycopg 3 | PostgreSQL-koppeling | — |
| gunicorn | App-server | — |
| argon2-cffi | Wachtwoordhashing Argon2id | SEC-AUT-02 |
| django-otp (+ qrcode) | Tweestapsverificatie (TOTP) en herstelcodes | FR-ACC-08, SEC-AUT-04 |
| django-axes (of gelijkwaardig) | Afremmen en blokkeren bij foute inlogpogingen | SEC-AUT-03, SEC-AUT-11 |
| django-csp (of Django-eigen CSP als beschikbaar) | Content-Security-Policy | SEC-HDR-02 |
| django-htmx | Herkennen van HTMX-verzoeken in views | E2 §4 |
| whitenoise | Statische bestanden met cache-headers | NFR-PRF-05 |
| httpx | Aanroepen van Mistral met time-outs | FR-GDS, SEC-EXT-01 |
| pgvector (Python) | Vectorveld en zoeken in Django | FR-KEN, ADR 0027 |
| PyYAML | Kop van kennisdocumenten lezen | FR-KEN-01 |
| htmx (JavaScript, zelf gehost) | Interactie | ADR 0018 |

**Ontwikkeling en controle**

pytest, pytest-django, pytest-cov, factory-boy, Playwright + axe-core (routetests en toegankelijkheid), ruff, mypy, django-stubs, djLint, Bandit, pip-audit, pip-licenses, Gitleaks, pip-tools.

**Toegestane licenties:** MIT, BSD, Apache-2.0, PSF, ISC, MPL-2.0, LGPL (als bibliotheek), OFL (lettertypen), Unlicense, MIT-0 (toegestaan door Loes op 4 december 2026). Andere: eerst Loes.

**Vastgestelde versies (stap 3, 4 december 2026).** Met hashes in `requirements.txt`; alle productiebibliotheken installeren onder Python 3.13, en de Django-uitbreidingen ondersteunen Django 5.2.

| Bibliotheek | Versie | Licentie |
| --- | --- | --- |
| Django | 5.2.20 | BSD-3-Clause |
| psycopg (binary) | 3.3.9 | LGPL-3.0 (als bibliotheek) |
| gunicorn | 27.0.1 | MIT |
| argon2-cffi | 25.1.0 | MIT |
| django-otp | 1.7.6 | Unlicense |
| qrcode | 8.2 | BSD |
| django-axes | 9.1.0 | MIT |
| django-csp | 4.0 | BSD (Django 5.2 heeft nog geen eigen CSP) |
| django-htmx | 1.29.0 | MIT |
| whitenoise | 6.12.0 | MIT |
| httpx | 0.29.0 | BSD-3-Clause |
| pgvector | 0.5.1 | MIT |
| PyYAML | 6.0.4 | MIT |

Onderliggende bibliotheken: MIT, BSD, Apache-2.0, PSF-2.0 en MPL-2.0 (certifi), plus cffi met MIT-0. `colorama` en `tzdata` staan erin omdat pip-tools op Windows vastzet; op de server zijn ze overbodig maar onschadelijk.

## 4. Configuratie (omgevingsvariabelen)

Alles in `.env` op de server (P08); in de repository alleen `.env.example` zonder waarden.

| Variabele | Voorbeeld / betekenis |
| --- | --- |
| `DJANGO_SETTINGS_MODULE` | `config.settings.prod` of `config.settings.test` |
| `DJANGO_SECRET_KEY` | Willekeurig, ≥ 50 tekens, per omgeving anders |
| `DJANGO_ALLOWED_HOSTS` | `hanumanchalisa.nl,www.hanumanchalisa.nl` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://hanumanchalisa.nl,https://www.hanumanchalisa.nl` |
| `DATABASE_URL` | Verbinding met de eigen `db`-container |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | Brevo SMTP |
| `EMAIL_FROM` | `info@hanumanchalisa.nl` (alleen het adres; de app zet er "Hanuman Chalisa" voor, #21) |
| `LERAAR_MELDING_EMAIL` | Adres van Loes voor meldingen |
| `MISTRAL_API_KEY` | Per omgeving anders |
| `MISTRAL_BASE_URL` | Standaard het EU-endpoint `https://api.eu.mistral.ai/v1`: alleen dat adres belooft verwerking in de EU (docs.mistral.ai, regional inference; #43). Het globale `api.mistral.ai` doet dat niet |
| `MISTRAL_MODEL` | `mistral-small-2603` (Mistral Small 4) |
| `GIDS_DAGLIMIET` | `20` |
| `GIDS_VERS_DAGLIMIET` | `5` (per student, per vers, per dag) |
| `GIDS_MAX_VRAAG_TEKENS` | `1000` |
| `GIDS_TIMEOUT_SECONDEN` | `30` |
| `GIDS_TOTAAL_DAGLIMIET` | `500` (alle studenten samen) |
| `GIDS_NIEUW_DAGLIMIET`, `GIDS_NIEUW_DAGEN` | `5`, `3` |
| `GIDS_SCHORS_NA`, `GIDS_SCHORS_UREN` | `3` geweigerde vragen binnen 24 u, `24` uur |
| `MODERATIE_MODEL` | `mistral-moderation-2603` (Mistral Moderation, via `/v1/chat/moderations`) |
| `EMBED_MODEL` | Mistral Embed (`mistral-embed`, 1024 dimensies; bevestigen in stap 5) |
| `KENNIS_TOP_N` | `8` blokken per vraag (was 6; bij een vers met 4 eigen blokken kwamen algemene blokken zoals de traditionele praktijk niet mee, #47) |
| `KENNIS_BLOK_TOKENS`, `KENNIS_OVERLAP_TOKENS` | `600`, `80`; geschat als 4 tokens per 3 woorden (#59) |
| `AANMELD_MAX_PER_UUR_PER_IP` | `5` |
| `DONATIE_URL` | Leeg = geen donatielink (FR-OPN-03) |
| `VERANTWOORDELIJKE` | Volledige naam van Loes in de privacyverklaring en de voorwaarden; leeg = "Loes" (#52) |
| `BEHEER_PAD` | Niet-standaard pad voor het beheerscherm (SEC-TOE-04); leeg = geen beheerscherm, `/admin/` bestaat nooit |
| `ONDERHOUDSMODUS` | `0` of `1` (NFR-BES-05) |
| `LOG_LEVEL` | `INFO` |

Instellingen in drie lagen: `base.py` (gedeeld), `test.py`, `prod.py`. Ontwikkeling gebruikt `dev.py` met verzonnen waarden.

## 5. Datamodel (velden)

Alle tabellen: `id` (automatisch), `aangemaakt` en `gewijzigd` (tijdstempel, UTC). "→ gebruiker (CASCADE)" = verwijzing die mee verdwijnt bij verwijderen van het account (FR-PRV-02).

**accounts.Gebruiker** (eigen gebruikersmodel, e-mail als inlognaam)

| Veld | Type | Regels |
| --- | --- | --- |
| `email` | e-mail, uniek, max. 254 | Kleine letters opgeslagen |
| `naam` | tekst, max. 80 | Verplicht |
| `rol` | keuze: student, leraar, beheerder | Standaard student; beheerder alleen via beheercommando op de server; leraar via een uitnodiging op de beheerpagina, terug naar student via laten stoppen (FR-ACC-10, ADR 0035, ADR 0041) |
| `begeleider` | → Gebruiker met rol leraar of beheerder, leeg = de beheerder (SET_NULL) | Alleen bij studenten; alleen de beheerder wijzigt het (FR-LER-07) |
| `kenmerk` | UUID, uniek | In de URL van het studentdetail (§6), geen oplopend nummer |
| `email_bevestigd` | datum/tijd, leeg = nee | — |
| `herkomst` | keuze: sociale media, tempel of satsang, via een bekende, zoekmachine, anders | Verplicht |
| `leeftijd_bevestigd` | ja/nee | Moet ja zijn |
| `toestemming_op`, `toestemming_versie` | datum/tijd, tekst | Verplicht (FR-ACC-02) |
| `gids_toestemming_op` | datum/tijd, leeg = geen | FR-GDS-02 |
| `laatst_actief` | datum/tijd | Bijgewerkt hooguit eens per uur |
| `inactief_gewaarschuwd_op` | datum/tijd, leeg | FR-PRV-03 |
| `geblokkeerd` | ja/nee | FR-LER-04 |
| `laatst_geopend_vers` | → inhoud.Vers, leeg | FR-PAD-05 |
| `wachtwoord` | hash (Argon2id, m=19 MiB, t=2, p=1: OWASP; `accounts/hashers.py`) | Django |

**accounts.Token** (bevestigen, herstellen, e-mail wijzigen): gebruiker (CASCADE), soort, hash van token, verloopt_op, gebruikt_op. Alleen de hash wordt opgeslagen (SEC-AUT-06).

**accounts.Uitnodiging** (FR-LER-09, ADR 0041): `naam`, `email` (uniek, kleine letters), `rol` (student of leraar), `begeleider` (→ Gebruiker, leeg = de beheerder; alleen bij een student), `door` (→ Gebruiker, de beheerder), hash van token (uniek), `verloopt_op` (7 dagen). Wordt verwijderd zodra het account is aangemaakt of de uitnodiging is ingetrokken.

**accounts.BekendApparaat** (leraar, FR-ACC-11): gebruiker (CASCADE), hash van apparaatkenmerk, eerst_gezien.

**inhoud.Vers**: `code` (D1, D2, 1–40, SD; uniek), `volgorde` (1–43), `station` (1–6), `devanagari`, `transliteratie`, `vertaling`, `titel`, `taal` (nu `nl`, ADR 0021).

**inhoud.Laag**: vers (→ Vers), `soort` (klank, woord, verhaal, stemmen, binnenkant, stilte), `tekst` (Markdown, beperkt: alinea's, nadruk, lijst), `bronnen`, `taal`. Uniek: vers + soort + taal.

**inhoud.Woord**: `woord`, `devanagari` (leeg), `betekenis`, `verzen` (lijst). **inhoud.Oefenvraag**: station, nummer (volgnummer binnen het station; uniek met station en taal), vraag, opties (lijst van 3–5), juist (index), uitleg. De vragen staan in `skill/oefenvragen/station-<n>.md`.

Alle vier de inhoudstabellen hebben ook `bron_hash`: de inhoud zoals de laatste import hem schreef. Wijkt de database daarvan af, dan heeft Loes de tekst aangepast; de import (`manage.py importeer_inhoud`) slaat die tekst dan over en vervangt hem alleen met `--overschrijf` (FR-INH-01). De export (`manage.py exporteer_inhoud`) schrijft de database terug naar `skill/` en verandert alleen wat anders is (FR-INH-03). Het beheerscherm is een eigen site, `kern.beheer.beheer`, met de inrichting in `inhoud/admin.py` (FR-INH-02).

**leerpad.Voortgang**: gebruiker (CASCADE), vers, laag-soort, `gelezen_op`; uniek per gebruiker + vers + laag. **leerpad.VersAfgerond**: gebruiker (CASCADE), vers, `afgerond_op`.

**reflecties.Reflectie**: gebruiker (CASCADE), vers, `tekst` (max. 5.000), `gedeeld` (standaard nee), `gedeeld_op`.

**oefenen.Resultaat**: gebruiker (CASCADE), oefenvraag, gekozen (index), goed (ja/nee). **oefenen.Leerkaart**: gebruiker (CASCADE), woord, status (ken ik / oefenen).

**reciteren.Logregel**: gebruiker (CASCADE), datum, aantal (1–1.008), notitie (max. 500).

**gids.Gesprek**: gebruiker (CASCADE), vers; uniek per gebruiker + vers. **gids.Bericht**: gesprek (CASCADE), rol (student/gids), tekst, tokens_in, tokens_uit, model, geweigerd (leeg of categorie), bronnen (titel en auteur/traditie van de meegestuurde kennisblokken, voor de bronregel; FR-KEN-05). **gids.Dagteller**: gebruiker (CASCADE, leeg = totaal), datum, aantal; uniek per gebruiker + datum. **gids.Schorsing**: gebruiker (CASCADE), tot, aantal_geweigerd, categorieën (alleen soorten, geen tekst).

**begeleiding.Opdracht**: id (UUID), student (CASCADE), schrijver (→ Gebruiker, SET_NULL), vers en/of station (beide mogen leeg), toelichting, streefdatum, afgerond_op, gelezen_op. **begeleiding.Reactie**: reflectie (CASCADE), schrijver (→ Gebruiker, SET_NULL), tekst, gelezen_op; een reactie op een opdracht is er niet (geen eis vraagt erom, #49). **begeleiding.Notitie**: student (CASCADE), schrijver (→ Gebruiker, SET_NULL), tekst.

**kennis.Document**: `pad` (uniek, relatief aan `kennis/`), titel, bron, auteur_traditie, soort, licentie (keuze uit FR-KEN-08), status (concept/goedgekeurd/ingetrokken), goedgekeurd_door, goedgekeurd_op, inhoud_hash, geimporteerd_op. **kennis.Blok**: document (CASCADE), volgnummer, tekst, tokens, `embedding` vector(1024) met HNSW-index (cosine). **kennis.Koppeling**: blok (CASCADE), soort (vers/persoon/episode/thema), waarde; index op (soort, waarde).

**feedback.Feedback**: gebruiker (CASCADE), vers (leeg = algemeen), tekst (max. 2.000), status (nieuw/verwerkt/niet verwerkt), notitie_leraar.

**privacy.Verwijderd**: willekeurig intern kenmerk, verwijderd_op (geen persoonsgegevens; FR-PRV-05).

**meldingen.Uitgaand**: aan (e-mail), sjabloon, context (alleen ID's, geen inhoud), pogingen, verstuurd_op, laatste_fout. Wordt na versturen 30 dagen bewaard.

**kern.Beveiligingslog**: tijd, gebeurtenis, gebruiker-ID (leeg), IP (ingekort), extra (zonder geheimen of inhoud); 90 dagen (SEC-LOG).

**kern.Backupronde**: tijd, gelukt, grootte in bytes; één regel per back-up, geschreven door `backup.py` met psql (#171). Voor het dashboard; geen persoonsgegevens.

**kern.Snelheidsteller**: IP-adres of IPv6-blok (sleutel), minuut, aantal; alleen de lopende minuut, oudere regels gaan bij de volgende telling weg (SEC-SRV-02, ADR 0037).

Indexen op alle verwijzingen en op (gebruiker, vers) waar opgevraagd. Database-beperkingen (`CHECK`, `UNIQUE`) waar hierboven "uniek" of een bereik staat.

## 6. Routes en rechten

| Pad | Scherm / actie | Rechten | HTMX |
| --- | --- | --- | --- |
| `/` | Welkom | iedereen | — |
| `/aanmelden/`, `/bevestig/<token>/` | Aanmelden, e-mail bevestigen | niet ingelogd | — |
| `/inloggen/`, `/uitloggen/`, `/inloggen/code/` | In-/uitloggen, tweede stap | — | — |
| `/wachtwoord/vergeten/`, `/wachtwoord/nieuw/<token>/` | Herstel | niet ingelogd | — |
| `/uitnodiging/<token>/` | Account afmaken vanuit een uitnodiging (FR-LER-09) | openbaar | — |
| `/pad/` | Mijn pad | student, bevestigd | — |
| `/pad/station/<1–6>/` | Station | student | — |
| `/vers/<code>/` | Versscherm | student | — |
| `/vers/<code>/laag/<soort>/` | Laag openen + als gelezen opslaan | student | deel: laaginhoud + chips |
| `/vers/<code>/afgerond/` | Vers afronden | student, POST | deel |
| `/vers/<code>/reflectie/` | Reflectie opslaan | student, POST | deel: lijst |
| `/reflecties/`, `/reflecties/<id>/…` | Overzicht, wijzigen, delen, verwijderen | eigenaar | deel: kaart |
| `/vers/<code>/gids/` | Gids-gesprek, vraag stellen | student, toestemming gids | deel: nieuw bericht |
| `/oefenen/station/<n>/` | Oefenen | student | deel: vraag/uitleg |
| `/woordenlijst/`, `/woordenlijst/kaarten/` | Woordenlijst, leerkaarten | student | deel: kaart |
| `/reciteren/` | Reciteren + logboek | student | deel: logboek |
| `/berichten/` | Opdrachten en reacties; openen markeert ze als gelezen | student | — |
| `/berichten/<id>/afgerond/` | Opdracht afgerond of toch nog niet | student, POST | — |
| `/feedback/` | Feedback geven | student, POST | deel |
| `/account/…` | Gegevens, wachtwoord, e-mail, tweestapsverificatie, gids-toestemming, downloaden, verwijderen | eigenaar; wijzigingen met wachtwoord | — |
| `/leraar/` | Overzicht (leraar: eigen studenten; beheerder: alle) | leraar | — |
| `/leraar/student/<id>/` | Student-detail | leraar | — |
| `/leraar/student/<id>/opdracht/`, `/notitie/` | Opdracht, notitie | leraar, POST | deel |
| `/leraar/reflectie/<id>/reactie/` | Reageren op gedeelde reflectie | leraar | deel |
| `/leraar/feedback/`, `/leraar/feedback/<id>/`, `/leraar/aanmeldingen/` | Feedback (status en notitie), aanmeldingen | leraar; wijzigen met POST | deel |
| `/leraar/student/<id>/blokkeren/` | Student blokkeren of deblokkeren | leraar, POST | — |
| `/leraar/student/<id>/uitloggen/` en `/leraar/uitloggen/` | Eén student, of iedereen behalve zichzelf, uitloggen zonder te blokkeren (SEC-SES-07) | beheerder, POST | — |
| `/leraar/kennis/` | Kennisbank: documenten, status, licentie, blokken, laatste import; alleen lezen (FR-KEN-07) | leraar | — |
| `/leraar/student/<id>/begeleider/` | Student koppelen of verplaatsen | beheerder, POST | — |
| `/leraar/dashboard/` | Dashboard voor de beheerder (FR-LER-13) | beheerder | — |
| `/leraar/beheer/` | Beheerpagina: uitnodigen, leraren, studenten, openstaande uitnodigingen (FR-LER-09) | beheerder; uitnodigen met POST | — |
| `/leraar/beheer/uitnodiging/<id>/opnieuw/`, `/intrekken/` | Uitnodiging opnieuw sturen of intrekken (FR-LER-10) | beheerder, POST | — |
| `/leraar/beheer/<id>/` | Eén account: naam en e-mail, leraar laten stoppen (FR-LER-10, FR-LER-11) | beheerder; wijzigen met POST | — |
| `/leraar/beheer/<id>/verwijderen/` | Account verwijderen na bevestiging (FR-LER-12) | beheerder; verwijderen met POST | — |
| `/<BEHEER_PAD>/` | Django-beheer (inhoud) | beheerder + wachtwoordbevestiging | — |
| `/privacy/`, `/voorwaarden/`, `/toegankelijkheid/` | Openbare teksten | iedereen | — |
| `/gezond` | Gezondheidscheck | iedereen | — |
| `/voorbeeld` | Voorbeeldpagina van het ontwerpsysteem (E8); op productie 404 (ASVS V13.4.5) | iedereen, lokaal en op test | — |

- Alle `POST`-acties met CSRF-token; geen wijzigingen via `GET`.
- `<id>` van reflecties, berichten en studenten in URL's: willekeurig kenmerk (UUID), geen oplopend nummer.
- "Niet van jou" → 404 (SEC-TOE-02).

## 7. E-mail

| Sjabloon | Aan | Inhoud (nooit reflectie- of gesprekstekst) |
| --- | --- | --- |
| `bevestigen` | Student | Link (24 u) |
| `wachtwoord_herstel` | Student | Link (1 u) |
| `email_wijzigen` | Nieuw adres; melding aan oud adres | Link / melding |
| `reactie_leraar`, `nieuwe_opdracht` | Student | "Je hebt een reactie/opdracht" + link |
| `reflectie_gedeeld` | Eigen leraar (geen leraar: beheerder) | Naam student + link |
| `nieuwe_feedback` | Eigen leraar en beheerder | Naam student + link |
| `nieuw_apparaat` | Leraar of beheerder zelf | Tijd en soort browser/apparaat, link om wachtwoord te wijzigen (geen locatiebepaling) |
| `uitnodiging` | Uitgenodigde student of leraar | Naam, link (7 dagen) |
| `leraar_uitgenodigd` | Beheerder | Naam van de nieuwe leraar, link naar de beheerpagina |
| `inactief_waarschuwing` | Student | Na 12 maanden; nog 1 maand |
| `account_verwijderd` | Student | Bevestiging |
| `gids_signalering` | Loes | Account (naam), soort(en) en aantal geweigerde vragen, schorsing tot; nooit de vraagtekst (FR-GDS-14) |

Via de wachtrij (`meldingen.Uitgaand`), verstuurd door cron elke minuut, max. 5 pogingen met oplopende wachttijd. Platte tekst + eenvoudige HTML in de huisstijl (E8). Alle teksten via vertaalbestanden.

## 8. AI-gids (Mistral)

| Onderdeel | Specificatie |
| --- | --- |
| Aanroep | Chat-completion via httpx naar `MISTRAL_BASE_URL`, model `MISTRAL_MODEL`: hoofdmodel `mistral-small-2603` (Mistral Small 4), met `reasoning_effort: "none"` (Small 4 is een redeneermodel). Moderatie (#46): `mistral-moderation-2603` via `/v1/chat/moderations` |
| Meegestuurd | 1) vaste systeemopdracht (`app/gids/opdracht.md`, met versie); 2) de inhoud van dit vers: tekst, transliteratie, vertaling en de zes lagen (`<vers>`); 3) de gevonden kennisblokken (`<bronmateriaal>`); 4) de laatste max. 6 berichten van dit gesprek; 5) de nieuwe vraag, gemarkeerd als tekst van de student (`<vraag_van_student>`). Deze markeringen worden uit alle meegestuurde tekst gehaald, zodat niets uit zijn blok kan breken (`gids/vraag.py`) |
| Niet meegestuurd | Naam, e-mail, ID of andere gegevens van de student (SEC-EXT-03) |
| Instellingen | Temperatuur laag (0,3); max. ca. 600 tokens antwoord |
| Time-out en fouten | 30 s; één nieuwe poging bij netwerkfout; daarna nette melding (FR-GDS-09); geen teller opgehoogd bij mislukking |
| Volgorde | Volgens SEC-GDS-01: toestemming → schorsing → limieten (student, nieuw account, totaal) → lengte → moderatie vraag → hoofdmodel → moderatie antwoord → opslaan → tellers +1 |
| Kennis zoeken | Vraag → vector (Mistral Embed) → top `KENNIS_TOP_N` blokken uit goedgekeurde documenten (cosine), blokken gekoppeld aan het huidige vers eerst; meegestuurd als gemarkeerd bronmateriaal met titel en auteur (SEC-KEN-01); bronnen onder het antwoord (FR-KEN-05) |
| Moderatie | Mistral Moderation op vraag en antwoord; afgekeurd → vriendelijke weigering, categorie opgeslagen bij vraag en weigering; moderatie onbereikbaar → geen aanroep hoofdmodel (SEC-GDS-02). Alleen de soorten seksueel, haat, geweld, gevaarlijk en crimineel weigeren. Gezondheid, zelfbeschadiging, geld, recht en persoonsgegevens niet: die vragen gaan naar de gids, die zonder advies naar hulp verwijst, zodat niemand die hulp zoekt wordt geschorst. Een geweigerde vraag gaat later niet mee als geschiedenis |
| Onderwerp | Systeemopdracht beperkt de gids tot de Chalisa; vriendelijke vaste weigertekst voor andere verzoeken (FR-GDS-11) |
| Uitvoer | Platte tekst, ontdaan van HTML; Markdown alleen alinea's en nadruk |
| Gebruik | Tokens per bericht opgeslagen; maandtotaal en kosten in leraarsoverzicht |
| Evaluatie | 20 vaste vragen (P16) als test in stap 8; in `make check` met een nep-Mistral (geen echte aanroepen in tests) |

## 9. Logging en bewaking

- Logformaat: één regel JSON per gebeurtenis (tijd, niveau, module, gebeurtenis, gebruiker-ID, verzoek-ID); geen persoonsgegevens of inhoud (NFR-PRV-02).
- Applicatielog naar stdout en naar een bestand op de server; logrotate bewaart 90 dagen (ADR 0032).
- Beveiligingsgebeurtenissen ook in `kern.Beveiligingslog` (SEC-LOG-01), zichtbaar voor de leraar.
- Fouten van niveau ERROR: elk uur gecontroleerd; melding via een heartbeat in Better Stack, die Loes één keer per storing mailt (ADR 0032). Een e-mail per soort fout kan erbij zodra Brevo werkt (#21).
- `/gezond` controleert: app draait, database bereikbaar. Externe uptime-dienst (P12) controleert elke 3 minuten.

**Logging per laag (ASVS V16.1.1, #154).** Gemeten op de server op 9 december 2026. Lezen kan alleen wie via SSH als `ubuntu` binnenkomt (sudo), plus Loes als beheerder in het beheerscherm voor het beveiligingslog.

| Laag | Wat | Formaat | Waar | Wie leest | Bewaard |
| --- | --- | --- | --- | --- | --- |
| App | Fouten, waarschuwingen, taken (`taak … klaar`); verkort IP, gebruiker-ID, geen inhoud (SEC-LOG-02) | JSON, één regel per gebeurtenis | `/srv/hanumanchalisa/logs/<omgeving>/app.jsonl` (map 700, `hanuman-app`) | root, `hanuman-app`; de bewaking alleen-lezen | 90 dagen, logrotate (SEC-LOG-03) |
| App (venster) | Dezelfde regels via stdout | JSON | Docker-log van `app` | root, groep `docker` | Maximaal 2 × 5 MB, en weg zodra de container opnieuw gemaakt wordt (elke uitrol) |
| Beveiligingslog | Gebeurtenissen van SEC-LOG-01, met verkort IP | Databasetabel `kern.Beveiligingslog` | PostgreSQL, en dus ook in de versleutelde back-up | De beheerder, alleen lezen in het beheerscherm | 90 dagen (`ruim_tokens_op`); in back-ups tot die verlopen (P11) |
| PostgreSQL | Start, stop, checkpoints, fouten; bij een fout de SQL-opdracht. Geen verbindingen of gewone opdrachten (`log_statement=none`) | Tekst, standaard van PostgreSQL | Docker-log van `db` | root, groep `docker` | Maximaal 2 × 5 MB |
| Proxy `uit` | Alleen waarschuwingen en fouten van nginx, geen verkeer | Tekst | Docker-log van `uit` | root, groep `docker` | Maximaal 2 × 5 MB |
| Caddy (van Kindstem) | Start, certificaten, fouten. Geen toegangslog voor deze site: het site-blok heeft geen `log` | JSON | Docker-log van `forgejo-caddy-1` | root, groep `docker` | Geen grens (Docker-standaard); weg bij een nieuwe container. Hoort bij Kindstem, dus niet door ons begrensd |
| Timers (systemd) | Start, einde en uitkomst van elke taak, met de uitvoer van de taak (`taak … klaar` met aantallen) | systemd-journaal | `/var/log/journal` | root, groepen `adm` en `systemd-journal` | Op grootte (standaard van journald, nu 761 MB); gedeeld met Kindstem, dus niet door ons ingekort |
| Server | SSH-aanmeldingen en `sudo`-opdrachten (`auth.log`), systeemmeldingen (`syslog`), blokkades (`fail2ban.log`) | Tekst | `/var/log/` | root, groep `adm` | 4 weken (logrotate, wekelijks × 4) |

Geen laag schrijft wachtwoorden, links of sleutels weg. Een `sudo`-opdracht komt met de hele opdrachtregel in `auth.log`; zet daarom geen e-mailadres of geheim in zo'n opdracht (P08).

## 10. Achtergrondtaken (timers)

Elke taak is een systemd-timer op de server (ADR 0033). Django-taken draaien in de app-container die al loopt: `docker compose exec -T app python manage.py <taak>`.

| Taak | Wanneer | Commando | Sinds |
| --- | --- | --- | --- |
| Mailwachtrij versturen | elke minuut | `manage.py verstuur_mail` | #21 |
| Verlopen tokens en sessies opruimen | dagelijks 02:00 | `manage.py ruim_tokens_op` | #112 |
| Inactieve accounts waarschuwen / verwijderen | dagelijks 02:30 | `hanuman-inactief@.timer` → `manage.py inactieve_accounts` | #51 |
| Verstuurde mails opruimen | dagelijks 03:00 | `manage.py ruim_mails_op` | #21 |
| Database-back-up | dagelijks 03:30 | `hanuman-backup@.timer` → `app/backup.py` (ADR 0031) | #16 |
| Fouten in het logboek en schijfruimte | elk uur | `hanuman-bewaking@.timer` → `app/bewaking.py` (ADR 0032) | #17 |
| Oude logs opruimen | dagelijks | logrotate, 90 dagen (ADR 0032) | #17 |

Systemd legt per run start, einde en uitkomst vast (`journalctl -u <timer>`). Een mislukte taak schrijft een ERROR in het logboek; de bewaking meldt die binnen een uur (ADR 0032).

## 11. Beveiligingsinstellingen Django (productie)

`DEBUG=False`; `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS` (≥ 1 jaar, met subdomeinen), `SECURE_PROXY_SSL_HEADER` (achter Caddy), `SESSION_COOKIE_SECURE`, `SESSION_COOKIE_HTTPONLY`, `SESSION_COOKIE_SAMESITE="Lax"`, `CSRF_COOKIE_SECURE`, `X_FRAME_OPTIONS="DENY"`, `SECURE_REFERRER_POLICY="strict-origin-when-cross-origin"`, `SECURE_CROSS_ORIGIN_OPENER_POLICY="same-origin"`, `PASSWORD_HASHERS` met Argon2 eerst, wachtwoordvalidatie (min. 12, 16 voor leraar; lijst van 46.227 gelekte wachtwoorden van 12 tekens of meer, `accounts/gelekte-wachtwoorden.txt.gz`, lokaal, geen externe dienst; #154), sessieduur volgens SEC-SES. CSP volgens SEC-HDR-02. `manage.py check --deploy` schoon (KWA-11).

## 12. Testinfrastructuur

| Onderdeel | Specificatie |
| --- | --- |
| Testdatabase | PostgreSQL (zelfde versie als productie), nooit SQLite |
| Testgegevens | factory-boy; vaste testinhoud (enkele verzen) voor snelle tests; volledige skill-import in één aparte test |
| Externe diensten | Mail naar Django-testpostvak; Mistral via een nep-dienst in tests |
| Browser-tests | Playwright (Chromium) voor routetests en axe-core |
| Belastingtest | Eenvoudig script met 20 gelijktijdige gebruikers op test (NFR-PRF-04), vóór livegang |
| Markering eisen | `@pytest.mark.eis(...)` → `make eisen` (E6) |
| Commando's | `make check` (alles, P03), `make test` (alleen tests), `make eisen` (dekking) |

## 13. Repository-indeling

```
app/                 Django-project
  config/            instellingen (base, dev, test, prod), urls, wsgi
  accounts/ inhoud/ leerpad/ reflecties/ oefenen/ reciteren/
  gids/ kennis/ begeleiding/ feedback/ privacy/ meldingen/ kern/
  templates/         basissjabloon, includes, per app
  static/            css/tokens.css, css/…, js/htmx.min.js, js/…, fonts/, svg/
  locale/nl/         vertaalbestanden
deploy/              Dockerfile, compose.test.yml, compose.prod.yml, Caddy-fragment, cron, back-upscript
docs/                blauwdruk, eisen, adr, procedures
skill/               leerinhoud (bron voor vers en lagen)
kennis/              kennisdocumenten voor de gids (Markdown met kop; P18)
Makefile, pyproject.toml, requirements*.txt, .env.example, CHANGELOG.md
```
