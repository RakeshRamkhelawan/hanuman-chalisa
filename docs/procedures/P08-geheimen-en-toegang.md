# P08 — Geheimen en toegang

**Doel:** wachtwoorden en sleutels zijn veilig bewaard, alleen waar nodig, en te vervangen.
**Eigenaar:** Loes · **Hoort bij:** ADR 0005, 0010, 0016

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
