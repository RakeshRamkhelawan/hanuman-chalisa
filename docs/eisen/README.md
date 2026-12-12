# Eisen

Alle eisen aan hanumanchalisa.nl versie 1, op elkaar afgestemd en genummerd. Samen met de blauwdruk (wat), de ADR's (waarom) en de procedures (hoe) vormen ze de basis voor de bouw.

| Document | Inhoud | Nummering |
| --- | --- | --- |
| [E1 Functionele eisen](E1-functionele-eisen.md) | Wat de app moet kunnen, per onderdeel en rol | FR-… |
| [E2 Architectuur](E2-architectuur.md) | Opbouw backend en frontend, en hoe ze aansluiten | — (ADR 0018, 0019, 0021, 0022) |
| [E3 Niet-functionele eisen](E3-niet-functionele-eisen.md) | Prestaties, beschikbaarheid, apparaten, onderhoud, privacy, kosten | NFR-… |
| [E4 Beveiliging](E4-beveiliging.md) | OWASP ASVS 5.0 niveau 2, vertaald naar deze app | SEC-… (ADR 0020) |
| [E5 Codekwaliteit](E5-codekwaliteit.md) | Automatische normen en afspraken | KWA-…, STD-… |
| [E6 Traceerbaarheid](E6-traceerbaarheid.md) | Koppeling eis → bouwstap → test | — |
| [E7 Technische specificatie](E7-technische-specificatie.md) | Server, Docker, bibliotheken, configuratie, datamodel op veldniveau, routes, e-mail, AI-gids, logging, cron, beveiligingsinstellingen, testinfrastructuur | — |
| [E8 Ontwerpsysteem](E8-ontwerpsysteem.md) | Kleuren, typografie, maten, ornamenten en componenten van richting A · Tempelboekje | — (ADR 0024) |
| [E9 SEO en AI-vindbaarheid](E9-seo-en-ai-vindbaarheid.md) | Vindbaarheid in Google en in AI-zoeksystemen, voor de publieke pagina's | VND-… (ADR 0042) |

## Uitgangspunten

- Tot 100 studenten in het eerste jaar.
- Nederlandstalig, voorbereid op Engels.
- Server-side pagina's met HTMX; Django 5.2 LTS, Python 3.13, PostgreSQL 17.
- OWASP ASVS 5.0 niveau 2; WCAG 2.1 AA.

## Wijzigen

Een eis wijzigen, toevoegen of schrappen gaat via P06: Loes beslist, Claude past eisen, blauwdruk, ADR's en procedures in één keer aan. Een eis verandert nooit stilzwijgend tijdens het bouwen.

## Vastgestelde waarden

Deze waarden zijn door Loes bevestigd op 4 december 2026:

| Onderwerp | Startwaarde | Eis |
| --- | --- | --- |
| Tweestapsverificatie | keuze voor iedereen, ook de leraar (besloten door Loes, ADR 0023) | FR-ACC-08, SEC-AUT-04/05 |
| "Staat stil" na | 14 dagen zonder activiteit | FR-LER-01 |
| Max. lengte reflectie / feedback / gidsvraag | 5.000 / 2.000 / 1.000 tekens | FR-REF-01, FR-FBK-01, FR-GDS-05 |
| Sessieduur student / leraar | 14 dagen (of 2 uur zonder "ingelogd blijven") / 30 min inactief, 8 uur max. | SEC-SES-03/04 |
| Minimale wachtwoordlengte | 12 tekens | SEC-AUT-01 |
| Logbestanden bewaren | 90 dagen | SEC-LOG-03 |
| Beschikbaarheid | 99% per maand | NFR-BES-01 |
