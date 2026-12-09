# P08 — Geheimen en toegang

**Doel:** wachtwoorden en sleutels zijn veilig bewaard, alleen waar nodig, en te vervangen.
**Eigenaar:** Loes · **Hoort bij:** ADR 0005, 0010, 0016, 0039

## Overzicht van geheimen

| Geheim | Waar gebruikt | Waar bewaard |
| --- | --- | --- |
| Django `SECRET_KEY` (test en prod apart) | App | `.env` op de server + kluis |
| Databasewachtwoord superuser (`POSTGRES_PASSWORD`, test en prod apart) | Alleen de database | `.env` op de server + kluis |
| Databasewachtwoord app (`APP_DB_WACHTWOORD`, test en prod apart; ADR 0038) | App, back-up | `.env` op de server (door de server aangemaakt) + kluis |
| Brevo SMTP/API-sleutel | E-mail | `.env` op de server + kluis |
| Mistral API-sleutel (test en prod apart) | AI-gids | `.env` op de server + kluis |
| Wachtwoord testomgeving (extra slot, `TESTOMGEVING_WACHTWOORD`) | App (ADR 0030) | `.env` van test + kluis |
| Versleutelingssleutel back-ups (geheime sleutel van age; de openbare staat in `compose.yml`) | Back-up (P11, ADR 0031) | Kluis + offline kopie (papier of USB) |
| S3-sleutel `backup` (`BACKUP_S3_SLEUTEL`, `BACKUP_S3_GEHEIM`) | Back-up | `.env` + kluis |
| Heartbeat-adres Better Stack (`BACKUP_HEARTBEAT_URL`) | Back-up | `.env` + kluis |
| Heartbeat-adres Better Stack (`BEWAKING_HEARTBEAT_URL`) | Bewaking (P12) | `.env` + kluis |
| Leraarsaccount Loes | App | Kluis |
| Testaccounts | Testomgeving | Kluis |
| SSH-sleutels | Server | Op het eigen apparaat, met wachtwoordzin |
| Inloggegevens OVH, Strato, Brevo, Mistral, GitHub | Beheer | Kluis, met tweestapsverificatie aan |

**Kluis:** Bitwarden op de Europese server (`vault.bitwarden.eu`), met tweestapsverificatie en een map "hanumanchalisa" (besluit #2, Loes, 4 december 2026).

## Cryptografie: algoritmen, sleutels en certificaten (ASVS V11.1.2, V11.4.1)

Overzicht van #154, 9 december 2026. Bijwerken als er een algoritme, sleutel of certificaat bij komt of verandert.

| Waarvoor | Algoritme | Sleutel of geheim | Waar |
| --- | --- | --- | --- |
| Wachtwoorden opslaan | Argon2id, m=19 MiB, t=2, p=1 (minimum van OWASP), eigen salt per wachtwoord | Geen sleutel | `accounts/hashers.py` (SEC-AUT-02) |
| Sessies laten vervallen bij een nieuw wachtwoord of een andere rol | HMAC-SHA256 (`salted_hmac`) | `SECRET_KEY` | `accounts/models.py::Gebruiker.get_session_auth_hash` |
| Sessie-ID, CSRF-token | Willekeurig uit de CSPRNG van het besturingssysteem (Django) | Geen | Sessies in de database (SEC-SES-01) |
| Bevestigings- en herstellinks, kenmerk van een bekend apparaat | 256 bits willekeurig (`secrets.token_urlsafe(32)`); de database bewaart alleen SHA-256 | Geen | `accounts/models.py::Token`, `accounts/apparaat.py` (SEC-AUT-06, SEC-AUT-10) |
| Herstelcodes van tweestap | 112 bits willekeurig; de database bewaart alleen SHA-256 | Geen | `accounts/models.py::Herstelcode` (SEC-AUT-04) |
| Tweestapsverificatie (TOTP) | HMAC-SHA1, 6 cijfers, 30 seconden (RFC 6238) | 160 bits per gebruiker, in de database (`otp_totp.TOTPDevice`) | django-otp (FR-ACC-08) |
| Extra wachtwoord van test | Vergelijken in vaste tijd (`hmac.compare_digest`) | `TESTOMGEVING_WACHTWOORD` | `kern/middleware.py` (ADR 0030) |
| Afremmen per account, inhoud en kennis herkennen | SHA-256 als kenmerk, geen beveiliging | Geen | `accounts/afremmen.py`, `inhoud/…/importeer_inhoud.py`, `kennis/` |
| Back-ups versleutelen | age: X25519 en ChaCha20-Poly1305 | Openbare sleutel in `compose.yml`; geheime sleutel bij Loes (kluis en offline) | `backup.py` (P11, ADR 0031) |
| Back-up uploaden | AWS Signature V4 (HMAC-SHA256) over https; MD5 alleen als controlegetal voor de upload (`usedforsecurity=False`) | `BACKUP_S3_SLEUTEL`, `BACKUP_S3_GEHEIM` | `backup.py` |
| Bezoekers naar de site | TLS 1.2 en 1.3 via Caddy (gemeten: ECDHE met AES-GCM); certificaat van Let's Encrypt, ECDSA P-256, dat Caddy zelf vernieuwt ruim voor het verloopt (geldig tot 5 maart 2027 bij de meting) | Privésleutel van het certificaat, alleen in de Caddy-container | `forgejo-caddy-1` (`docs/server.md`) |
| Mistral, Better Stack, opslag bij OVH | https met certificaatcontrole; de proxy `uit` laat TLS dicht | API-sleutels en heartbeat-adressen in `.env` | ADR 0038, SEC-EXT-01 |
| Brevo | SMTP met STARTTLS | `EMAIL_HOST_PASSWORD` | E7 §7 |
| Beheer van de server | SSH met een ed25519-sleutel; hostsleutels ed25519, ECDSA en RSA | Privésleutel op het eigen apparaat, met wachtwoordzin | P07 |

**Hashfuncties (V11.4.1).** Waar een hash iets beveiligt, is het SHA-256, HMAC-SHA256 of Argon2id. MD5 komt alleen voor als controlegetal voor de upload, met `usedforsecurity=False`. HMAC-SHA1 in TOTP is de standaard die elke authenticator-app kent. De zwakte van SHA1 zit in botsingen, en die spelen bij een HMAC geen rol; RFC 6238 schrijft het zo voor.

**Binnen de server zonder TLS:** van Caddy naar de app en van de app naar de database. Dat is een bewuste afwijking (V12.3.1, V12.3.3, ADR 0038).

## Tweestap kwijt: telefoon én herstelcodes (ASVS V6.4.4)

Met een verloren telefoon logt iemand in met een herstelcode. Is hij ook die codes kwijt, dan zet de beheerder tweestap uit. De controle is minstens zo sterk als bij het aanmaken van het account, waar het e-mailadres en het wachtwoord samen het account maakten:

1. **Verzoek per mail**, vanaf het e-mailadres van het account, naar Loes. Een verzoek via een ander adres, de telefoon of een bericht van iemand anders gaat niet door.
2. **Bevestiging via dat adres.** Loes stuurt een **nieuwe** mail (geen antwoord op het verzoek) naar het adres van het account: "Klopt het dat je tweestap kwijt bent? Antwoord met ja." Pas na dat antwoord gaat het verder. Zo is bewezen dat de aanvrager de mailbox van het account heeft.
3. **Leraar of beheerder:** daarnaast een gesprek met beeld of in persoon, omdat dit account gegevens van studenten ziet.
4. **Uitzetten.** Loes geeft in de chat akkoord. Claude zet tweestap uit op de server, net zoals het scherm doet: het apparaat en de herstelcodes van die gebruiker verdwijnen, en er komt een regel `tweestap_uit` in het beveiligingslog met `door: beheerder`. Het e-mailadres gaat via een scriptbestand naar de server, niet in de opdrachtregel: `sudo` schrijft die in `auth.log`.
5. **Na afloop.** De gebruiker logt in met alleen het wachtwoord en zet tweestap meteen opnieuw aan. Een leraar ziet tot dan geen gegevens van studenten (ADR 0035). Loes noteert datum en account-ID (geen adres) in `docs/privacy/verzoeken.md`.

Wie het wachtwoord ook kwijt is, gebruikt eerst "Wachtwoord vergeten" en volgt daarna deze stappen.

## Regels

- Geheimen **nooit** in de chat, in de repository, in documenten, in e-mail of in een reviewpakket.
- Claude vraagt nooit om een geheim te plakken. Loes zet een geheim zelf in het `.env`-bestand op de server, of Claude laat de server er zelf een aanmaken (bijv. een willekeurige `SECRET_KEY`) en Loes neemt het over in de kluis.
- `.env`-bestanden: rechten 600, eigenaar `hanuman`. In de repository staat alleen `.env.example` met lege waarden.
- Test en productie hebben altijd **verschillende** geheimen.
- Tweestapsverificatie aan bij OVH, Strato, Brevo, Mistral en GitHub.

## Vervangen (rotatie)

- **Direct** bij: (vermoeden van) uitlekken, verloren apparaat, geheim per ongeluk gecommit of geplakt.
- **Jaarlijks**: API-sleutels (Brevo, Mistral) en databasewachtwoorden.
- Werkwijze: nieuw geheim maken → in `.env` en kluis zetten → app herstarten → controleren dat alles werkt → oud geheim intrekken.

## Toegang beëindigen

Apparaat verloren of vervangen: de SSH-sleutel van dat apparaat verwijderen van de server, en de geheimen vervangen die op dat apparaat stonden.
