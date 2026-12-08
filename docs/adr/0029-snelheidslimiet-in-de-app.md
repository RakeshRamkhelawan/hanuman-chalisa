# 0029. Snelheidslimiet in de app in plaats van in Caddy

- **Status:** Geaccepteerd; de opslag van de tellers is vervangen door ADR 0037
- **Datum:** 2026-12-04
- **Besloten door:** Loes

## Context

SEC-SRV-02 en ADR 0025 vragen om een snelheidslimiet in Caddy: 300 verzoeken per minuut per IP-adres voor de hele site, strenger op inloggen, aanmelden en de gids. De app staat achter de gedeelde Caddy van Kindstem (besluit #7). Die Caddy (`caddy:2-alpine`) heeft geen module voor snelheidslimieten; daarvoor moet de container met een extra module worden gebouwd. Dat verandert de webserver van Kindstem, en die blijft volgens de harde grenzen ongemoeid. Een fout daarin legt bovendien alle Kindstem-sites plat.

## Besluit

De snelheidslimiet zit in de app, als middleware in Django (`kern.middleware.snelheidslimiet`):

- Per IP-adres, per minuut, voor de hele site; start 300 verzoeken (`SNELHEIDSLIMIET_PER_MINUUT`). Daarboven antwoordt de app met 429 "Te veel verzoeken" en `Retry-After`.
- Het IP-adres komt uit de laatste waarde van `X-Forwarded-For`, die Caddy zelf zet; de app is alleen via Caddy bereikbaar.
- De tellers staan in de databasecache van Django, zodat alle werkprocessen dezelfde telling zien.
- Statische bestanden (WhiteNoise) en `/gezond` tellen niet mee.
- De strengere limieten komen bij de schermen zelf: inloggen met django-axes (stap 4), aanmelden met `AANMELD_MAX_PER_UUR_PER_IP` (stap 4), de gids met de gidslimieten (stap 8).

Dit vervangt "snelheidslimieten in Caddy" in ADR 0025, SEC-SRV-02, E7 §1 en P07.

## Overwogen alternatieven

- **Een eigen Caddy voor deze app**, met de module, tussen de gedeelde Caddy en de app: raakt Kindstem niet, maar is een extra container met een eigen gebouwd image en meer onderhoud.
- **De gedeelde Caddy ombouwen met de module:** werkt voor de hele server, maar verandert de webserver van Kindstem.

## Gevolgen

Verkeer boven de limiet komt eerst langs Caddy de app in voordat het wordt geweigerd; bij 100 studenten is dat geen probleem. Elke telling is een kleine schrijfactie in de database. De limiet is met tests te bewijzen en per scherm strenger te maken. Bij een echte aanval met veel verkeer beschermt fail2ban (SEC-SRV-01) de server, niet deze limiet.
