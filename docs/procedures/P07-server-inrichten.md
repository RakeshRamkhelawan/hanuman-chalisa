# P07 — Server inrichten (bouwstap 3)

**Doel:** de app krijgt een eigen, afgeschermde plek op de OVH-server, zonder Kindstem te raken.
**Eigenaar:** Loes · **Uitvoerder:** Claude via Claude desktop · **Hoort bij:** ADR 0005

## Vooraf: inventarisatie (alleen lezen, niets wijzigen)

Claude bekijkt en rapporteert aan Loes, vóór er iets verandert:

- besturingssysteem en versie;
- geheugen, processor, vrije schijfruimte;
- wat er draait: Docker ja/nee, welke containers, welke webserver (Caddy, Nginx, Apache) en wie poort 80/443 gebruikt;
- hoe Kindstem is opgezet (map, containers, database) — alleen om eromheen te bouwen;
- firewall-instellingen en SSH-instellingen;
- bestaande back-ups.

**Beslispunt:** op basis hiervan kiest Loes hoe de app naast Kindstem komt. Als Kindstem al een webserver op poort 80/443 gebruikt, komt de app daarachter (of wordt die webserver Caddy) — dit gebeurt pas na uitdrukkelijk akkoord, omdat het Kindstem kan raken.

## Inrichting (na akkoord)

| # | Handeling | Controle |
| --- | --- | --- |
| 1 | Systeemgebruiker `hanuman` zonder wachtwoord-login | `id hanuman` |
| 2 | Map `/srv/hanumanchalisa/{prod,test,backups}` van gebruiker `hanuman` | rechten 750 |
| 3 | SSH: alleen sleutels, geen root-login, geen wachtwoorden; één sleutel per apparaat van Loes | inloggen met wachtwoord faalt |
| 4 | Firewall: alleen 22, 80, 443 open | poortscan van buitenaf |
| 5 | Automatische beveiligingsupdates aan | instelling gecontroleerd |
| 5a | fail2ban (of gelijkwaardig) voor SSH en de site; snelheidslimieten in de app (SEC-SRV-01/02, ADR 0029) | proef: herhaald fout inloggen → IP tijdelijk geblokkeerd |
| 6 | Docker en Docker Compose (als nog niet aanwezig) | `docker compose version` |
| 7 | Twee Compose-projecten: `hanuman-test` en `hanuman-prod`, elk met eigen app- en databasecontainer en eigen netwerk | `docker ps` |
| 8 | Databasepoort niet naar buiten | alleen bereikbaar binnen het eigen Docker-netwerk |
| 9 | Caddy: `test.hanumanchalisa.nl` en `hanumanchalisa.nl` + `www`; het extra wachtwoord voor test zit in de app (ADR 0030) | https werkt, certificaat geldig; test geeft 401 zonder wachtwoord |
| 10 | `.env`-bestanden per omgeving, rechten 600 (P08) | niet leesbaar voor anderen |
| 11 | Back-up ingericht en één keer hersteld (P11) | hersteltest geslaagd |
| 12 | Bewaking ingesteld (P12) | testmelding ontvangen |

## Vastleggen

`docs/server.md` (zonder geheimen): wat er draait, waar, welke poorten, welke versies, en de uitkomst van de inventarisatie. Bijwerken bij elke wijziging.

## Nooit

- Iets van Kindstem stoppen, wijzigen of verwijderen.
- `docker system prune` of andere opruimcommando's die alle containers raken.
- Iets verwijderen of overschrijven zonder uitdrukkelijk akkoord van Loes.
