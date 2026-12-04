# Procedures

Hoe we elke handeling uitvoeren. De blauwdruk zegt **wat** we bouwen, de ADR's **waarom**, deze procedures **hoe**.

## Ontwikkelen

| Nr | Procedure | Wanneer |
| --- | --- | --- |
| P01 | [Werkwijze per issue](P01-werkwijze-per-bouwstap.md) | Elk issue, elke iteratie en het einde van een bouwstap |
| P02 | [Git, takken en versies](P02-git-en-versies.md) | Elke commit, samenvoeging en release |
| P03 | [Lokale controles (`make check`)](P03-lokale-controles.md) | Vóór elke push |
| P04 | [Testen](P04-testen.md) | Elke bouwstap |
| P05 | [Code-review met een tweede AI-model](P05-code-review-met-ai.md) | Vóór livegang, na risicovolle wijzigingen |
| P06 | [Documentatie bijhouden en besluiten wijzigen](P06-documentatie-bijhouden.md) | Na elke stap, bij elk nieuw besluit |

## Server en beheer

| Nr | Procedure | Wanneer |
| --- | --- | --- |
| P07 | [Server inrichten](P07-server-inrichten.md) | Bouwstap 3 |
| P08 | [Geheimen en toegang](P08-geheimen-en-toegang.md) | Altijd; rotatie jaarlijks en bij incident |
| P09 | [Domein (Strato) en e-mail (Brevo)](P09-dns-en-email.md) | Bouwstap 3–4 |
| P10 | [Uitrollen en terugdraaien](P10-uitrollen-en-terugdraaien.md) | Elke uitrol |
| P11 | [Back-up en herstel](P11-backup-en-herstel.md) | Dagelijks; hersteltest elk kwartaal |
| P12 | [Storingen en bewaking](P12-storingen-en-bewaking.md) | Bij elke storing |
| P13 | [Maandelijkse onderhoudsronde](P13-maandelijks-onderhoud.md) | Elke maand |

## Privacy, inhoud en kwaliteit

| Nr | Procedure | Wanneer |
| --- | --- | --- |
| P14 | [Privacy en AVG](P14-privacy-en-avg.md) | Vóór livegang; bij elk verzoek of datalek |
| P15 | [Inhoudsbeheer](P15-inhoudsbeheer.md) | Bij elke inhoudswijziging; feedback maandelijks |
| P16 | [Beheer van de AI-gids](P16-ai-gids-beheer.md) | Bouwstap 8; maandelijks; bij wijziging |
| P17 | [Toegankelijkheid toetsen](P17-toegankelijkheid.md) | Elk scherm; vóór livegang |
| P18 | [Kennis toevoegen aan de gids](P18-kennis-toevoegen.md) | Bij elk nieuw kennisdocument |

## Nog vast te leggen (beslispunten)

| Beslispunt | Procedure | Uiterlijk |
| --- | --- | --- |
| Welke wachtwoordkluis (bijv. Bitwarden of KeePassXC) | P08 | Vóór stap 3 |
| Welke externe back-upopslag in de EU | P11 | Stap 3 |
| Welke gratis uptime-dienst | P12 | Stap 3 |
| Bestaat mailbox info@hanumanchalisa.nl | P09 | Stap 3–4 |
| Daglimiet en maandbudget AI-gids (voorstel 20 vragen / € 10) | P16 | Stap 8 |
| Volledige naam en contactadres voor de privacyverklaring | P14 | Stap 10 |
