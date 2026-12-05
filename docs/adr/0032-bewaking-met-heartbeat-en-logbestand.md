# 0032. Bewaking: logbestand met logrotate, fouten en schijfruimte via een heartbeat

- **Status:** Geaccepteerd
- **Datum:** 2026-12-05
- **Besloten door:** Loes

## Context

E7 §9 vraagt een logboek van 90 dagen "via Docker naar bestand", een e-mail aan Loes bij elke soort fout (hooguit één per uur) en een controle op schijfruimte (P12). Docker bewaart logs niet per tijd, en ze verdwijnen zodra een container opnieuw wordt gemaakt, dus bij elke uitrol. E-mail versturen kan pas met Brevo (#21).

## Besluit

- **Logboek:** één regel JSON per gebeurtenis (`app/kern/logboek.py`): tijd, niveau, module, gebeurtenis, verzoeknummer, intern gebruikerskenmerk en een ingekort IP-adres (IPv4 /24, IPv6 /48). Bij een verzoek staat alleen het routepatroon in het logboek (`wachtwoord/reset/<token>/`), nooit het echte pad. Bij een fout komen de soort fout en de plek in de code in het logboek, maar niet de fouttekst: daar kan invoer van een student in staan. Gunicorn schrijft geen toegangslog meer: daarin staan volledige IP-adressen en links.
- **Bewaren:** de app schrijft naar stdout (voor `docker logs`) en naar `/srv/hanumanchalisa/logs/<omgeving>/app.jsonl`. Logrotate op de server maakt elke nacht een nieuw bestand en haalt bestanden ouder dan 90 dagen weg (`deploy/logrotate/hanumanchalisa`).
- **Fouten en schijfruimte:** elk uur draait `app/bewaking.py` (timer `hanuman-bewaking@.timer`). Staat er in het afgelopen uur een regel van niveau ERROR in het logboek, of is er minder dan 15% schijfruimte vrij, dan meldt het script `/fail` bij een heartbeat in Better Stack. Anders meldt het zich gewoon. Better Stack mailt Loes één keer per storing, ook als het script helemaal niet draait.
- **Uptime:** een monitor in Better Stack op `/gezond`, elke 3 minuten (P12).

## Overwogen alternatieven

- **Docker-logs met een groottegrens:** geen 90 dagen, en weg bij elke uitrol.
- **Logs naar Better Stack sturen:** dan staan ze bij een derde partij, en het gratis plan bewaart maar een paar dagen.
- **Wachten op Brevo voor foutmails:** tot die tijd merkt niemand een fout op.

## Gevolgen

Loes krijgt bij een fout één mail van Better Stack zonder details; Claude zoekt de details op in het logboek. Een mail per soort fout kan erbij zodra Brevo werkt (#21). Een fout die blijft optreden, houdt de heartbeat rood: dan komt er geen nieuwe mail, en een nieuwe soort fout valt in dezelfde storing.
