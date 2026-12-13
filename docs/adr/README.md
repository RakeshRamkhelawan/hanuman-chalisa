# Architectuurbesluiten (ADR's)

Elk technisch besluit voor hanumanchalisa.nl, met het waarom. Zie [0001](0001-werken-met-adrs.md) voor de werkwijze.

| Nr | Besluit | Status |
| --- | --- | --- |
| 0001 | [Werken met ADR's](0001-werken-met-adrs.md) | Geaccepteerd |
| 0002 | [Zelfstandige webapp op eigen server in plaats van een artefact op claude.ai](0002-zelfstandige-webapp.md) | Geaccepteerd |
| 0003 | [Django als framework](0003-django.md) | Geaccepteerd |
| 0004 | [PostgreSQL als database](0004-postgresql.md) | Geaccepteerd |
| 0005 | [Docker Compose en Caddy, naast Kindstem op één OVH-server](0005-docker-caddy-ovh.md) | Geaccepteerd |
| 0006 | [Accounts: e-mail en wachtwoord, e-mailbevestiging, twee rollen](0006-accounts-en-rollen.md) | Geaccepteerd; rollen vervangen door 0035 |
| 0007 | [Autorisatie server-side, bewezen met toegangstests](0007-autorisatie-server-side.md) | Geaccepteerd |
| 0008 | [Privacy by design](0008-privacy-by-design.md) | Geaccepteerd |
| 0009 | [Leerinhoud gescheiden van gebruikersgegevens, met de skill als bron](0009-inhoud-gescheiden.md) | Geaccepteerd |
| 0010 | [E-mail via Brevo, afzender info@hanumanchalisa.nl](0010-email-brevo.md) | Geaccepteerd |
| 0011 | [Lokale controles in plaats van GitHub Actions](0011-lokale-controles.md) | Geaccepteerd |
| 0012 | [Git-werkwijze: een tak per bouwstap, akkoord van Loes](0012-git-werkwijze.md) | Vervangen door 0026 |
| 0013 | [Uitrollen, back-ups en terugdraaien](0013-uitrollen-backup-terugdraaien.md) | Geaccepteerd |
| 0014 | [Bewaking via een externe uptime-dienst](0014-bewaking.md) | Geaccepteerd |
| 0015 | [Stijl en toegankelijkheid (WCAG 2.1 AA)](0015-stijl-toegankelijkheid.md) | Geaccepteerd |
| 0016 | [AI-gids in versie 1 met Mistral Small 4 via het EU-endpoint](0016-ai-gids-mistral.md) | Geaccepteerd |
| 0017 | [Code-review door een tweede AI-model](0017-code-review-door-ai.md) | Geaccepteerd |
| 0018 | [Frontend: server-side pagina's met HTMX](0018-frontend-server-side-htmx.md) | Geaccepteerd |
| 0019 | [Backend: modulaire monoliet met service-laag en cron](0019-modulaire-monoliet.md) | Geaccepteerd |
| 0020 | [Beveiligingsnorm: OWASP ASVS 5.0, niveau 2](0020-beveiligingsnorm-asvs-l2.md) | Geaccepteerd |
| 0021 | [Taal: Nederlands, voorbereid op Engels](0021-taal-en-vertaling.md) | Geaccepteerd |
| 0022 | [Versies van Python, Django en PostgreSQL](0022-versiebeleid.md) | Geaccepteerd |
| 0023 | [Tweestapsverificatie als keuze voor iedereen](0023-tweestapsverificatie-optioneel.md) | Geaccepteerd |
| 0024 | [Ontwerp: richting A · Tempelboekje](0024-ontwerp-tempelboekje.md) | Geaccepteerd |
| 0025 | [Bescherming tegen aanvallen en misbruik van de gids](0025-misbruik-en-aanvallen.md) | Geaccepteerd |
| 0026 | [Werken met issues, een kanbanbord en iteraties van maximaal 5 dagen](0026-issues-kanban-iteraties.md) | Geaccepteerd |
| 0027 | [Kennisbank voor de gids met zoeken op betekenis (pgvector)](0027-kennisbank-pgvector.md) | Geaccepteerd |
| 0028 | [Iteraties vullen op het kritieke pad, in twee sporen](0028-iteraties-kritieke-pad.md) | Geaccepteerd |
| 0029 | [Snelheidslimiet in de app in plaats van in Caddy](0029-snelheidslimiet-in-de-app.md) | Geaccepteerd |
| 0030 | [Extra wachtwoord voor de testomgeving in de app](0030-extra-wachtwoord-in-de-app.md) | Geaccepteerd |
| 0031 | [Back-ups: versleuteld met age, gestart door een timer, gemeld via Better Stack](0031-backups-met-age-en-timer.md) | Geaccepteerd |
| 0032 | [Bewaking: logbestand met logrotate, fouten en schijfruimte via een heartbeat](0032-bewaking-met-heartbeat-en-logbestand.md) | Geaccepteerd |
| 0033 | [Achtergrondtaken als timers op de server, niet in een cron-container](0033-achtergrondtaken-als-timers.md) | Geaccepteerd |
| 0034 | [Stations naar thema, en zes lagen langs lichaam, gevoel, verstand en ziel](0034-stations-en-lagen-per-vers.md) | Geaccepteerd |
| 0035 | [Meerdere leraren: elke student heeft één leraar, Loes is beheerder](0035-meerdere-leraren.md) | Geaccepteerd |
| 0036 | [Claude test, Loes geeft akkoord](0036-claude-test.md) | Geaccepteerd |
| 0037 | [Snelheidsteller in een eigen tabel, met één databasevraag](0037-snelheidsteller-in-eigen-tabel.md) | Geaccepteerd |
| 0038 | [Eigen netwerk naar Caddy, uitgaand via een proxy, en een eigen databasegebruiker](0038-eigen-netwerk-proxy-en-databasegebruiker.md) | Voorgesteld |
| 0039 | [Geheimen in `.env` met rechten 600, met een kopie in Bitwarden, zonder kluisdienst](0039-geheimen-in-env-zonder-kluisdienst.md) | Voorgesteld |
| 0041 | [Beheerpagina: de beheerder nodigt studenten en leraren uit en regelt hun accounts](0041-beheerpagina-uitnodigen.md) | Voorgesteld |
| 0042 | [AI-crawlerbeleid en `llms.txt`](0042-ai-crawlerbeleid-en-llmstxt.md) | Voorgesteld |
| 0043 | [Anoniem vragenlog voor de gids: zicht op gaten in de kennisbank](0043-anoniem-vragenlog-gids.md) | Voorstel |
