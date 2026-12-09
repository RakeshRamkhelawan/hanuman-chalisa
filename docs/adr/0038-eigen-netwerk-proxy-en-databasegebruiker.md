# 0038. Eigen netwerk naar Caddy, uitgaand via een proxy, en een eigen databasegebruiker

- **Status:** Voorgesteld (akkoord van Loes op de keuzes in de chat, 9 december 2026; definitief met PR van #153)
- **Datum:** 2026-12-09
- **Besloten door:** Loes
- **Vervangt:** in besluit #7 (`docs/server.md`) de regel "De container `app` sluit aan op het bestaande netwerk `forgejo_default`"

## Context

Bij de verificatie vóór livegang (#54) en in de review door een tweede AI-model (#55) bleven vier serverpunten open:

- **Netwerk naar Caddy:** de app hing aan `forgejo_default`, het netwerk van de gedeelde Caddy. Daar zitten ook Forgejo en zijn CI-runner. Het verkeer van Caddy naar de app is http, dus onversleuteld (ASVS V12.3.1, V12.3.3).
- **Vervalst bezoekersadres:** de app geloofde `X-Forwarded-For` van elk adres. Een andere container op dat netwerk kon zo een bezoekersadres verzinnen en de snelheidslimiet omzeilen (review H1).
- **Uitgaand verkeer:** de app kon naar elk adres op internet (V13.2.5).
- **Databasegebruiker:** de app logde in als `hanuman`, de superuser die de PostgreSQL-image aanmaakt (V13.2.2). Vindt een aanvaller ooit een fout in de app, dan kan hij met die gebruiker alles in PostgreSQL, ook opdrachten op de databaseserver (`COPY … PROGRAM`).

## Besluit

1. **Eigen netwerk.** Caddy en de app praten over `hanumanchalisa-web`, een afgesloten Docker-netwerk (`--internal`, subnet `172.30.53.0/24`) met alleen Caddy (vast adres `172.30.53.2`) en de apps van test en productie. Forgejo en zijn runner zitten er niet op. Caddy krijgt dit netwerk erbij in `/home/ubuntu/forgejo/docker-compose.yml`. Dat is de enige wijziging aan Kindstem, met akkoord van Loes, en de Kindstem-sites zelf veranderen niet. Het verkeer blijft http: TLS binnen de server zou een eigen certificaat in Caddy vragen. Een netwerk zonder andere containers geeft dezelfde bescherming tegen meelezen.
2. **Alleen Caddy zet het bezoekersadres.** De app gelooft `X-Forwarded-For` alleen als het verzoek van `172.30.53.2` komt (`PROXY_ADRES`, `kern/logboek.py::klant_ip`).
3. **Uitgaand via een proxy.** App, back-up en bewaking zitten alleen op afgesloten netwerken. De enige weg naar buiten is de dienst `uit`: nginx met de stream-module, zonder rechten en alleen-lezen. Op het netwerk `intern` draagt `uit` de namen van de toegestane diensten (Docker-aliassen). Wie `api.eu.mistral.ai` opzoekt, komt dus bij de proxy uit. Die kijkt naar de naam in de TLS-groet (SNI) en stuurt alleen door wat in `deploy/uit/nginx.conf` staat: Mistral, Better Stack, de opslag bij OVH en (poort 587) Brevo. TLS blijft van begin tot eind dicht: de proxy heeft geen sleutels en leest niets mee. De app zelf hoeft er niets voor te weten.
4. **Eigen databasegebruiker.** De app en de back-up loggen in als `hanuman_app`: geen superuser, wel eigenaar van de eigen tabellen, zodat migraties blijven werken. `deploy/db/app-gebruiker.sh` maakt die gebruiker aan bij een lege database. Op een bestaande database draait het één keer met de hand, en dan gaan de tabellen naar `hanuman_app` over. Het wachtwoord van de superuser krijgt alleen de dienst `db`.
5. **Elke dienst alleen de eigen geheimen.** Geen `env_file: .env` meer. Elke dienst noemt in `compose.yml` de variabelen die hij nodig heeft (review L6). Een test controleert dat de lijst van de app compleet is.

## Overwogen alternatieven

- **Gedeeld netwerk houden, als afwijking vastleggen:** niets aan Caddy, maar de CI-runner blijft naast de app staan, en uitgaand verkeer blijft vrij.
- **TLS tussen Caddy en de app:** vraagt een certificaat in de app en vertrouwen daarin in Caddy (een extra bestand in de Caddy-container). Meer werk aan Kindstem voor weinig extra, nu het netwerk alleen van ons is.
- **Uitgaande allowlist in de firewall (nftables):** de diensten wisselen van IP-adres (CDN's), en regels op de gedeelde server raken ook Kindstem.
- **Een HTTP-proxy met `HTTPS_PROXY`:** de SMTP-verbinding van Django kan niet via een HTTP-proxy, en elke bibliotheek moet de proxy zelf ondersteunen.

## Gevolgen

- Een nieuwe uitgaande dienst vraagt twee regels: een in `deploy/uit/nginx.conf` en een alias in `compose.yml`. De test `test_alleen_de_proxy_komt_op_internet_en_alleen_naar_de_lijst` bewaakt dat die twee gelijk blijven.
- `uit` zoekt namen op bij Quad9 en Cloudflare (9.9.9.9, 1.1.1.1), niet bij de DNS van Docker. Die zou voor de aliassen de proxy zelf teruggeven.
- Wordt de Caddy-container opnieuw gemaakt, dan komt hij weer op `hanumanchalisa-web` met hetzelfde adres, want het staat in de compose van Forgejo. Een `docker compose down` daar verwijdert het netwerk niet, omdat het extern is.
- Bezoekers via IPv6 komen via Docker binnen met één intern adres. Daarom krijgen de domeinen van deze app geen AAAA-record (V15.3.4, `docs/server.md`).
- Een nieuwe omgeving (productie) krijgt `APP_DB_WACHTWOORD` in `.env` vóór de eerste start. Dan maakt de database de gebruiker zelf aan.
