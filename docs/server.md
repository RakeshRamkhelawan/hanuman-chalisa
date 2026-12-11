# De OVH-server

Wat er op de server draait, waar, met welke poorten en versies. Zonder geheimen. Bijwerken bij elke wijziging (P07).

**Laatst bijgewerkt:** 9 december 2026: eigen netwerk, uitgaande proxy en databasegebruiker (#153). Eerder: 5 december 2026: inventarisatie vooraf (#6, alleen gelezen), de inrichting voor deze app (#8), het DNS-record voor test (#14), de containers van de testomgeving (#13) test live achter Caddy (#15), de extensie vector (#58) en de dagelijkse back-up (#16); 6 december 2026: leerinhoud geïmporteerd op test (#32), export van de leerinhoud (#35).

## Server

| Onderdeel | Waarde |
| --- | --- |
| Naam | `vps-9a453a73` |
| Adres | 57.128.203.163; SSH als `ubuntu@git.kindstem.nl`, poort 22 |
| Besturingssysteem | Ubuntu 26.04 LTS, kernel 7.0 |
| Processor | 6 kernen |
| Geheugen | 11 GiB, waarvan ongeveer 9 GiB beschikbaar; geen swap |
| Schijf | 96 GB, waarvan 82 GB vrij (16% gebruikt) |
| Docker | Docker Engine 29.1.3, Docker Compose 2.40.3 |
| Gebruiker `ubuntu` | In de groep `docker`; `sudo` werkt zonder wachtwoord |

**Budget van E7 §1:** de app, de database en cron samen ≤ 1,2 GB geheugen en ≤ 10 GB schijf. Daarna blijft ongeveer 70% van het geheugen en ruim 70% van de schijf vrij. Dat is ruim boven de ondergrens van 25% en 20%.

## Wat er draait (alles van Kindstem en Forgejo)

Drie Compose-projecten, allemaal in de thuismap van `ubuntu`:

| Project | Map | Containers |
| --- | --- | --- |
| `forgejo` | `/home/ubuntu/forgejo/` | `forgejo` (Git-server, poort 2222), `forgejo-runner`, `forgejo-caddy-1` (de webserver) |
| `kindstem` | `/home/ubuntu/kindstem/` | `kindstem-api`, `kindstem-taken`, `kindstem-evaluatie`, `kindstem-db` (PostgreSQL 17.11) |
| `mail` | `/home/ubuntu/mail/` | `kindstem-mail` (mailserver, poorten 25, 465, 587, 993), `kindstem-webmail` |

- **Docker-netwerken:** `forgejo_default` en `kindstem-netwerk`. De Kindstem-database zit alleen op `kindstem-netwerk` en staat niet open naar buiten.
- **Volumes:** vier, van Kindstem en de runner.
- **Geheugengebruik:** alle containers samen ongeveer 1,2 GB.

## Webserver: één Caddy voor de hele server

- Poort 80 en 443 zijn van de container `forgejo-caddy-1` (`caddy:2-alpine`). Er draait geen Caddy, Nginx of Apache als systeemdienst.
- De configuratie staat in `/home/ubuntu/forgejo/Caddyfile`, met tien sites voor `*.kindstem.nl`. Er staat ook een `Caddyfile.bak` naast.
- Caddy zit op beide netwerken (`forgejo_default` en `kindstem-netwerk`). Zo bereikt hij de Kindstem-containers. Statische Kindstem-sites zijn als mappen in de container gekoppeld.

**Besluit #7 (Loes, 4 december 2026): de app komt achter deze bestaande Caddy.**

- ~~De container `app` sluit aan op het bestaande netwerk `forgejo_default`.~~ Sinds 9 december 2026 (#153, ADR 0038) praten Caddy en de app over het afgesloten netwerk `hanumanchalisa-web` (subnet `172.30.53.0/24`, Caddy op `172.30.53.2`). Dat is het netwerk `web` uit E7 §2. Caddy kreeg dat netwerk erbij in `/home/ubuntu/forgejo/docker-compose.yml` (kopie van daarvoor: `docker-compose.yml.2026-12-09-voor-hanumanchalisa-web`), met akkoord van Loes. Verder verandert er niets aan Caddy en aan Kindstem.
- `db` en `cron` blijven op het eigen netwerk `intern` van de app.
- Kindstem wordt maar op één plek geraakt: site-blokken in `/home/ubuntu/forgejo/Caddyfile`, voor `test.hanumanchalisa.nl` (staat erin sinds 5 december 2026, #15) en voor `hanumanchalisa.nl` met `www` (sinds 10 december 2026, #56; tekst in `deploy/caddy/hanumanchalisa.nl.caddy`). De bestaande blokken blijven ongewijzigd. De kopieën van daarvoor staan ernaast als `Caddyfile.2026-12-05-voor-hanumanchalisa` en `Caddyfile.2026-12-10-voor-hanumanchalisa-prod`.
- De Caddyfile is als los bestand in de container gekoppeld. Wijzig hem daarom zonder een nieuw bestand te maken (`>>` of `cat kopie > Caddyfile`); `mv` of een editor die een nieuw bestand schrijft, maakt dat de container de oude versie blijft zien.
- Elke wijziging aan de Caddyfile volgt deze volgorde:
  1. Loes krijgt vooraf een melding;
  2. er komt een kopie met datum naast het bestand;
  3. `caddy validate` keurt de nieuwe versie goed;
  4. `caddy reload` laadt haar zonder herstart. Is de nieuwe versie fout, dan blijft de oude draaien;
  5. de Kindstem-sites worden daarna gecontroleerd.

## Beveiliging

| Onderdeel | Stand | Eis (P07, SEC-SRV) |
| --- | --- | --- |
| Firewall (ufw) | Aan sinds #8 (was **uit**), met de poorten hieronder | Alleen 22, 80, 443 open, plus wat Kindstem nodig heeft |
| Open poorten | 22 (SSH), 80, 443, 2222 (Forgejo), 25, 465, 587, 993 (mail) | De mailpoorten en 2222 horen bij Kindstem |
| SSH met wachtwoord | Uit sinds #8 (was **aan**) | Alleen sleutels |
| SSH als root | Uit sinds #8 (was: alleen met sleutel, maar root had geen sleutels) | Geen root-login |
| fail2ban | Aan voor SSH sinds #8 (was **niet actief**); de site volgt met #13 | Aan voor SSH en de site |
| Automatische beveiligingsupdates | Aan | Aan |

## Back-ups

Bij de inventarisatie (#6) waren op de server geen back-ups van databases te zien. Voor Kindstem is dat nog zo; misschien regelt OVH back-ups van de hele server.

**Deze app (#16, P11, ADR 0031):**

| Onderdeel | Waarde |
| --- | --- |
| Timer | `hanuman-backup@test.timer`, elke nacht 03:30 (Amsterdam), start `docker compose run --rm backup` in `/srv/hanumanchalisa/test`. Bestanden uit `deploy/systemd/`, geïnstalleerd in `/etc/systemd/system/` op 5 december 2026 |
| Lokale kopieën | `/srv/hanumanchalisa/backups`, eigenaar uid 10001, rechten 700; 7 dagen |
| Logboek | Dezelfde run zet `app.jsonl.1` (het logboek van gisteren) versleuteld met age in de opslag, als `<omgeving>-log-JJJJMMDD.jsonl.age` (SEC-LOG-05, #155). De dienst `backup` leest de logmap alleen |
| Opslag | OVH, bucket `hanumanchalisa-backups` in Frankfurt, versiebeheer en Object Lock (Compliance, 30 dagen); eigenaar `beheer` (sleutels alleen in Bitwarden) |
| Sleutel van de server | Gebruiker `backup`, beleid `deploy/ovh/backup-beleid.json`: alleen toevoegen |
| Geheimen | `BACKUP_S3_SLEUTEL`, `BACKUP_S3_GEHEIM`, `BACKUP_HEARTBEAT_URL` in `.env` van test (door Loes, 5 december 2026) |
| Melding | Heartbeat "Back-up hanumanchalisa (test)" in Better Stack: 1 dag, 2 uur extra |

Gecontroleerd op 5 december 2026: eerste back-up gelukt en versleuteld (5437 bytes), ook via de timer; wisproef met de sleutel van `backup`: toevoegen 200, wissen 403, een versie wissen 403, lijsten 403, lezen 403; hersteltest geslaagd (`docs/hersteltests.md`); Kindstem vooraf en achteraf 200.

Herhalen van de wisproef: zie het stapverslag van #16; het script draait in de dienst `backup` en toont alleen statuscodes.

## Bewaking en logboek (#17, P12, ADR 0032)

| Onderdeel | Waarde |
| --- | --- |
| Logboek | `/srv/hanumanchalisa/logs/<omgeving>/app.jsonl`, één regel JSON per gebeurtenis; map eigenaar `hanuman-app`, rechten 700 |
| Rotatie | `/etc/logrotate.d/hanumanchalisa` (uit `deploy/logrotate/`): elke nacht, 90 dagen, als `hanuman-app` met groep `hanuman` |
| Gebruiker `hanuman-app` | Systeemgebruiker zonder login, uid en gid 10001: dezelfde uid als de gebruiker in de container. Aangemaakt op 5 december 2026, omdat logrotate alleen namen kent |
| Timer | `hanuman-bewaking@test.timer`, elk uur; start `docker compose run --rm bewaking` (bestanden uit `deploy/systemd/`) |
| Geheim | `BEWAKING_HEARTBEAT_URL` in `.env` van test |
| Melding | Heartbeat "Bewaking hanumanchalisa (test)" in Better Stack; monitor op `test.hanumanchalisa.nl/gezond` |

Een nieuwe omgeving (bijv. prod) krijgt eerst haar logmap: `sudo install -d -o 10001 -g 10001 -m 700 /srv/hanumanchalisa/logs/<omgeving>`. Zonder die map start de app niet.

Gecontroleerd op 5 december 2026: logregels zijn JSON, zonder token, e-mailadres of volledig IP-adres; rotatie geforceerd, waarna de app zelf een nieuw bestand begon; Kindstem 200.

**Bevinding:** bezoekers via IPv6 komen bij de app binnen met een adres uit het Docker-netwerk (172.18.x), via IPv4 met hun echte adres. Waarschijnlijk vertaalt Docker IPv6 naar IPv4 voor de gedeelde Caddy. Gevolg: alle IPv6-bezoekers delen één snelheidslimiet (#13), en het logboek ziet hun adres niet. **Besluit (Loes, 9 december 2026, #153):** de domeinen van deze app krijgen geen AAAA-record; iedereen komt via IPv4 binnen met het echte adres. Ook `hanumanchalisa.nl` en `www` krijgen bij de livegang alleen een A-record.

**Klok (V16.2.2):** de server synchroniseert met chrony (`timedatectl`: `NTPSynchronized=yes`, tijdzone UTC). De bewakingsdienst geeft die stand mee aan de bewaking (`KLOK_GESYNCHRONISEERD`); staat de klok niet gelijk, dan meldt de bewaking een storing. Na een wijziging aan `deploy/systemd/hanuman-bewaking@.service`: opnieuw installeren met `sudo install -m 644 …` en `sudo systemctl daemon-reload`.

## Mail versturen (#21, E7 §7, ADR 0033)

Mails gaan via de wachtrij (`meldingen.Uitgaand`). De timer `hanuman-mail@<omgeving>.timer` start elke minuut `docker compose exec -T app python manage.py verstuur_mail`. Mislukt een mail, dan volgen nieuwe pogingen na 1, 5, 30 en 120 minuten. Na 5 pogingen schrijft de taak een ERROR in het logboek; die meldt de bewaking. Tekst en HTML worden gewist na verzenden of opgeven, en de hele regel na 30 dagen. Een run met werk schrijft één regel `taak verstuur_mail klaar …`; een run zonder werk schrijft niets.

Installeren (bestanden uit `deploy/systemd/`):

```bash
sudo install -m 644 deploy/systemd/hanuman-mail@.service deploy/systemd/hanuman-mail@.timer /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now hanuman-mail@<omgeving>.timer
```

Controleren: `systemctl list-timers 'hanuman-mail@*'` en `journalctl -u hanuman-mail@<omgeving> -n 5`.

## Opruimen (#112, E7)

De timer `hanuman-opruimen@<omgeving>.timer` start elke nacht om 02:00 `docker compose exec -T app python manage.py ruim_tokens_op`. Dat verwijdert gebruikte en verlopen links (bevestigen, wachtwoord herstellen), verlopen sessies en regels uit het beveiligingslog ouder dan 90 dagen (SEC-LOG-03, #30). Een run met werk schrijft één regel `taak ruim_tokens_op klaar …` met de aantallen.

Installeren (bestanden uit `deploy/systemd/`):

```bash
sudo install -m 644 deploy/systemd/hanuman-opruimen@.service deploy/systemd/hanuman-opruimen@.timer /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now hanuman-opruimen@<omgeving>.timer
```

Controleren: `systemctl list-timers 'hanuman-opruimen@*'` en `journalctl -u hanuman-opruimen@<omgeving> -n 5`.

## Inactieve accounts (#51, FR-PRV-03)

De timer `hanuman-inactief@<omgeving>.timer` start elke nacht om 02:30 `docker compose exec -T app python manage.py inactieve_accounts`. Een student die 12 maanden niet heeft ingelogd krijgt een mail; logt die een maand daarna nog steeds niet in, dan verdwijnt het account met alles erop. Leraars en de beheerder blijven buiten schot. Een run met werk schrijft één regel `taak inactieve_accounts klaar …` met de aantallen (gewaarschuwd, verwijderd, terug).

De timer verwijdert gegevens: installeren mag, aanzetten pas na akkoord van Loes in een eigen vraag (CLAUDE.md, harde grenzen). Op test staat hij aan sinds 8 december 2026, op productie sinds 10 december 2026, beide na haar akkoord en een back-up.

```bash
sudo install -m 644 deploy/systemd/hanuman-inactief@.service deploy/systemd/hanuman-inactief@.timer /etc/systemd/system/
sudo systemctl daemon-reload
# Pas na akkoord van Loes:
sudo systemctl enable --now hanuman-inactief@<omgeving>.timer
```

Controleren: `systemctl list-timers 'hanuman-inactief@*'` en `journalctl -u hanuman-inactief@<omgeving> -n 5`.

## Testaccount (#24)

Zolang aanmelden (#22) er nog niet is, maakt Loes op test zelf een bevestigd testaccount. Het wachtwoord typt ze in, onzichtbaar; het komt alleen als hash in de database:

```bash
sudo sh -c "cd /srv/hanumanchalisa/test && docker compose exec app python manage.py maak_testaccount <e-mail> <naam>"
```

Op productie weigert het commando (`OMGEVING=prod`).

## Rol toekennen (#20, FR-ACC-10)

Een rol kan alleen hier, nooit via de app (ADR 0035: `student`, `leraar` of `beheerder`; Loes is beheerder):

```bash
sudo sh -c "cd /srv/hanumanchalisa/<omgeving> && docker compose exec -T app python manage.py zet_rol <e-mail> beheerder"
```

Terugzetten met `student`. Welke leraar een student begeleidt, regelt de beheerder in de app (`/leraar/student/<kenmerk>/`). Alleen na een verzoek van Loes in de chat.

## Leerinhoud importeren (#32, FR-INH-01)

Leest verzen, lagen en woorden uit `skill/` (in het image: `/skill`) in de database:

```bash
sudo sh -c "cd /srv/hanumanchalisa/<omgeving> && docker compose exec -T app python manage.py importeer_inhoud" </dev/null
```

Herhaalbaar. Wat Loes in de database heeft aangepast, slaat de import over en meldt hij; `--overschrijf` vervangt het toch, alleen na haar akkoord. Op test gedraaid op 6 december 2026: 43 verzen, 258 lagen, 47 woorden; de tweede keer bleef alles ongewijzigd.

## Leerinhoud exporteren (#35, FR-INH-03, P15)

Schrijft de inhoud uit de database terug naar een kopie van de skill in een nieuwe tijdelijke map in de container, en stuurt die als tar naar de eigen computer. Het script (`<omgeving>` invullen):

```bash
set -e
cd /tmp
sudo sh -c 'cd /srv/hanumanchalisa/<omgeving> && docker compose exec -T app sh -c "d=\$(mktemp -d) && cp -r /skill \$d/ && python manage.py exporteer_inhoud --map \$d/skill >&2 && tar -C \$d -c skill"' </dev/null
```

Vanuit Bash: `mkdir <map> && ssh ubuntu@git.kindstem.nl 'bash -s' < export.sh | tar -x -C <map>`. Geef `<map>` als POSIX-pad (`/c/…`): met het Windows-pad uit `$TEMP` faalt `tar`.

De export noemt de bestanden die anders zijn dan de skill in het image ("Bijgewerkt: …"), of meldt dat er geen verschil is. Kopieer alleen die bestanden naar `skill/`, op een eigen tak; Loes keurt de wijziging goed in een pull request. De database verandert niet.

## Kennis importeren (#59, FR-KEN-03, P18)

Leest de kennisdocumenten uit `kennis/` (in het image: `/kennis`) en de referentiebestanden van de skill (`/skill/references`) in de kennisbank:

```bash
sudo sh -c "cd /srv/hanumanchalisa/<omgeving> && docker compose exec -T app python manage.py importeer_kennis" </dev/null
```

Herhaalbaar: alleen een nieuw of gewijzigd document wordt opnieuw ingelezen, een verwijderd document verdwijnt. Alleen een goedgekeurd document gaat naar Mistral Embed en krijgt blokken; daarvoor moet `MISTRAL_API_KEY` in `.env` staan (P08). Een document met een onvolledige kop of een niet-toegestane licentie wordt niet ingelezen; de import noemt het bestand en de reden.

## Domein

De naamservers zijn die van Strato (`docks05.rzone.de`, `shades09.rzone.de`). `hanumanchalisa.nl` wijst sinds 10 december 2026 naar deze server: A `57.128.203.163` en AAAA `2001:41d0:601:1100::5996` (#56, door Loes bij Strato); `www` is een CNAME naar het domein zelf. Daarvoor wees het naar de parkeerpagina van Strato. Het MX-record (`smtp.rzone.de`) bleef ongewijzigd. `test.hanumanchalisa.nl` wijst sinds 4 december 2026 naar deze server: A `57.128.203.163` en AAAA `2001:41d0:601:1100::5996` (#14, door Loes bij Strato).

Let op: vanaf de computer van Loes geeft DNS opvragen soms antwoorden met "ziggo.nl", omdat de internetaanbieder zich met DNS bemoeit. Controleer DNS daarom vanaf de server (`dig @1.1.1.1`), of met een naam die op een punt eindigt (`nslookup -type=TXT hanumanchalisa.nl. 1.1.1.1`).

## E-mail (#19, P09, ADR 0010)

Ingesteld door Loes op 5 december 2026, gecontroleerd in de openbare DNS:

| Record | Waarde | Waarvoor |
| --- | --- | --- |
| MX | `smtp.rzone.de` (al aanwezig) | Mailbox `info@hanumanchalisa.nl` bij Strato (aangemaakt 5 december 2026; wachtwoord in Bitwarden) |
| TXT `@` | `brevo-code:…` | Verificatie van het domein bij Brevo |
| TXT `@` | `v=spf1 redirect=_spf.strato.com` | SPF voor mail via Strato ("Standaard STRATO mailserver"); Brevo heeft geen SPF nodig |
| CNAME `brevo1._domainkey`, `brevo2._domainkey` | `b1`/`b2.hanumanchalisa-nl.dkim.brevo.com` | DKIM voor mail via Brevo |
| TXT `_dmarc` | `v=DMARC1;p=reject;` (al aanwezig, "STRATO standaard DMARC-regel") | Strenger dan P09 (`p=none`); Brevo accepteert het, en de testmail kwam erdoor |

Strato ondertekent mail vanuit de mailbox info@ zelf met DKIM (`strato-dkim-0002`, `d=hanumanchalisa.nl`); er is geen schakelaar voor. Testmail vanuit de webmail naar Gmail (5 december 2026): SPF, DKIM en DMARC pass, maar in Spam: een nieuw domein met een mail "test"/"test". Dat is reputatie en inhoud, geen instelling; "Geen spam" aanklikken helpt.

- **Brevo:** domein geverifieerd, afzender `info@hanumanchalisa.nl` geverifieerd. SMTP-login en SMTP-sleutel ("hanumanchalisa test 2") in Bitwarden en als `EMAIL_*` in `.env` van test.
- **Testmail** van test naar info@ (5 december 2026): SPF pass, DKIM pass (`d=hanumanchalisa.nl`, `s=brevo1`), DMARC pass (`p=REJECT`).
- **Bevinding:** Brevo zet in elke mail een trackingplaatje en een afmeldlink, en maakt van platte tekst HTML. Per mail uitzetten kan niet. "Anonymous email tracking" staat aan, zodat opens niet aan een persoon gekoppeld worden. Of tracking helemaal uit kan (bij Brevo navragen) of een andere dienst beter past, beslist Loes; dat hoort bij de privacytoets (#53).

## Inrichting voor deze app (#8)

| Stap | Wat | Controle | Datum |
| --- | --- | --- | --- |
| 1 | Systeemgebruiker `hanuman` (uid 104), zonder wachtwoord (`L`) en zonder inlog (`/usr/sbin/nologin`). Mappen `/srv/hanumanchalisa/{prod,test,backups}`, eigenaar `hanuman`, rechten 750; `ubuntu` komt er alleen met `sudo` in | `id hanuman`, `passwd -S`, `stat`; alle Kindstem-containers draaien nog | 4 december 2026 |
| 2 | SSH alleen met sleutels: `/etc/ssh/sshd_config.d/10-hanumanchalisa.conf` met `PasswordAuthentication no`, `KbdInteractiveAuthentication no` en `PermitRootLogin no`. Het gaat voor `50-cloud-init.conf`, waar wachtwoorden nog aan stonden. Vooraf waren er 9.908 mislukte wachtwoordpogingen in 24 uur | `sshd -t` en `sshd -T`; inloggen met sleutel lukt; met wachtwoord en als root: "Permission denied (publickey)"; kindstem.nl en git.kindstem.nl geven 200 | 4 december 2026 |
| 3 | fail2ban 1.1.0 uit de Ubuntu-pakketten, met de standaardinstelling van Ubuntu: jail `sshd` via het systemd-journaal, blokkeren met nftables. De jail voor de site komt met het inloggen in stap 4: pas dan zijn er mislukte pogingen om op te letten. De snelheidslimiet zit in de app (ADR 0029) | `systemctl is-active fail2ban`; `fail2ban-client status sshd`: binnen een minuut 2 adressen geblokkeerd | 4 december 2026 |
| 4 | Firewall ufw aan, ook voor IPv6: inkomend standaard geweigerd, uitgaand vrij. Toegestaan zijn 22 (SSH), 80 en 443 (Caddy), 2222 (Forgejo) en 25, 465, 587 en 993 (Kindstem-mail). Tijdens het aanzetten stond er een automatische terugval (`ufw disable` na 5 minuten); die is na de controle opgeheven. Let op: poorten die Docker openzet, lopen langs ufw heen. De regels voor 80, 443, 2222 en de mail leggen vast wat open hoort te staan | Nieuwe SSH-verbinding lukt; kindstem.nl, git, portaal en webmail geven 200; 2222, 465, 587 en 993 open van buitenaf; 25 geeft de banner van de mailserver en ufw blokkeert er niets (het internet van Loes laat uitgaand 25 zelf niet door); alle containers draaien | 4 december 2026 |
| 5 | Automatische beveiligingsupdates: stonden al aan, niets gewijzigd | `unattended-upgrades` actief; `20auto-upgrades` op 1 | 4 december 2026 |

## Testomgeving (#13)

| Onderdeel | Waarde |
| --- | --- |
| Map | `/srv/hanumanchalisa/test`, een kloon van de repository (eigenaar `hanuman`) |
| Geheimen | `/srv/hanumanchalisa/test/.env`, rechten 600, door Loes aangemaakt op 5 december 2026 (P08); daarin ook `TESTOMGEVING_WACHTWOORD` (ADR 0030) |
| Beheerscherm | `BEHEER_PAD` in `.env` (test en productie elk een eigen): een lange willekeurige tekenreeks die alleen Loes weet (Bitwarden, map "hanumanchalisa"). Het beheerscherm staat dan op `/<BEHEER_PAD>/`; zonder `BEHEER_PAD` is er geen beheerscherm (#27, SEC-TOE-04) |
| Tak | De kloon staat op de tak die getest wordt; uitrollen volgens P10-A |
| Starten | `sudo sh -c 'cd /srv/hanumanchalisa/test && docker compose up -d --build'` |
| Containers | `hanuman-test-app-1` (Gunicorn, gebruiker `app`, alleen-lezen) en `hanuman-test-db-1` (`pgvector/pgvector:0.8.2-pg17`), elk maximaal 512 MB |
| Netwerken | `hanuman-test_intern` (afgesloten: app, database, back-up, bewaking en de proxy `uit`), `hanumanchalisa-web` (afgesloten: alleen Caddy en de app, alias `hanuman-test-app`) en `hanuman-test_uitgaand` (alleen `uit`). Sinds 9 december 2026 (#153, ADR 0038) |
| Uitgaand | Alleen via `hanuman-test-uit-1` (nginx, `deploy/uit/nginx.conf`): Mistral, Brevo (587), Better Stack, de opslag bij OVH. De rest wordt geweigerd |
| Databasegebruiker | `hanuman_app` voor de app en de back-up: geen superuser, eigenaar van de eigen tabellen (`deploy/db/app-gebruiker.sh`). Wachtwoord `APP_DB_WACHTWOORD` in `.env`, door de server aangemaakt op 9 december 2026. De superuser `hanuman` (`POSTGRES_PASSWORD`) krijgt alleen de container `db` |
| Volume | `hanuman-test_pgdata` |
| Extensies | `vector` 0.8.2 (pgvector, ADR 0027), aangezet door de migratie `kennis.0001` op 5 december 2026 (#58) |
| Poorten | Geen enkele poort open op de server; Caddy bereikt de app via het netwerk |

Gecontroleerd op 5 december 2026: app en database gezond; `/voorbeeld` geeft 200 via het netwerk van Caddy; de database is vanaf dat netwerk niet te vinden en poort 5432 luistert nergens; geheugen 91 MB (app) en 24 MB (database); kindstem.nl, git, portaal, webmail en beheer geven vooraf en achteraf 200 en alle Kindstem-containers draaien. 

Live sinds 5 december 2026 (#15): `https://test.hanumanchalisa.nl` met een certificaat van Let's Encrypt (geldig tot 5 maart 2027, Caddy vernieuwt het zelf). Over IPv4 en IPv6: `/gezond` 200, elke andere pagina 401 zonder het extra wachtwoord, ook met een verkeerd wachtwoord; http stuurt door naar https. De 401 heeft alle beveiligingsheaders. Kindstem vooraf en achteraf 200, alle containers draaien.

## Productie (#56)

Live sinds 10 december 2026 op `https://hanumanchalisa.nl`; `www` stuurt door naar het domein zelf (301), http naar https (308). Certificaat van Let's Encrypt, door Caddy zelf aangevraagd.

| Onderdeel | Waarde |
| --- | --- |
| Map | `/srv/hanumanchalisa/prod`, kloon van de repository op een tag: `v1.0.0` (`cf83507`) op 10 december 2026, `v1.1.0` (`3eccafc`, dashboard #171) op dezelfde avond, `v1.1.1` (`6e2d934`, #174) op 11 december 2026 met de kennisbank opnieuw ingelezen, `v1.2.0` (`47b99a7`, telefoon #177) dezelfde dag, `v1.3.0` (`130114f`, installeerbaar als app #180) ook, `v1.4.0` (`8b05add`, tekeningen bij de verzen #183) ook; uitrollen volgens P10-B |
| Geheimen | `/srv/hanumanchalisa/prod/.env`, rechten 600, eigenaar `hanuman`. `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, `APP_DB_WACHTWOORD` en `BEHEER_PAD` door de server aangemaakt en door Loes in Bitwarden gezet ("productie: geheimen van de server"); de mailinstellingen zonder wachtwoord gekopieerd van test; de overige geheimen door Loes met `hanuman-geheim` |
| `hanuman-geheim` | `/usr/local/sbin/hanuman-geheim` (root, 755), uit `deploy/geheim.py`. `sudo hanuman-geheim NAAM` vraagt een geheim onzichtbaar, vergelijkt alleen de vorm met test, toont alleen ja/nee en vervangt de regel in `.env` van productie |
| Mail | Voorlopig met de SMTP-sleutel van test ("hanumanchalisa test 2"), besluit Loes 10 december 2026: twee nieuwe sleutels werden door Brevo geweigerd, omdat ze in het Brevo-account van Kindstem stonden. Een eigen sleutel voor productie volgt |
| Containers | `hanuman-prod-app-1`, `hanuman-prod-db-1`, `hanuman-prod-uit-1`; netwerken en grenzen als op test |
| Logboek | `/srv/hanumanchalisa/logs/prod` (700, uid 10001) |
| Inhoud | `importeer_inhoud` (43 verzen, 258 lagen, 47 woorden, 46 oefenvragen) en `importeer_kennis` (138 documenten, 141 blokken) op 10 december 2026 |
| Back-up | `hanuman-backup@prod.timer`; opslaggebruiker `backup-prod` bij OVH met hetzelfde beleid (`deploy/ovh/backup-beleid.json`), zodat test en productie elk een eigen sleutel hebben. Heartbeat "Back-up hanumanchalisa (prod)" |
| Bewaking en mail | `hanuman-bewaking@prod.timer` en `hanuman-mail@prod.timer` aan |
| Opruimen en inactief | `hanuman-opruimen@prod.timer` en `hanuman-inactief@prod.timer` aan sinds 10 december 2026, na akkoord van Loes in een eigen vraag en een back-up vooraf (`prod-20261210T212448Z.dump.age`) |
| Beheerder | Het account van Loes, rol `beheerder` gezet met `zet_rol` op 10 december 2026 |

Gecontroleerd op 10 december 2026: eerste back-up gelukt (`prod-20261210T204010Z.dump.age`); bewakingsrun en mailtimer `Result=success`; `/gezond` en `/` 200 over IPv4 en IPv6; beveiligingsheaders (CSP, HSTS, X-Frame-Options, nosniff, Referrer- en Permissions-Policy) aanwezig; rooktest (teruggedraaid): leerpad en vers D1 200, vraag aan de gids 302 met een antwoord van 1093 tekens; bevestigingsmail aan Loes verstuurd en bevestigd; Kindstem en test vooraf en achteraf 200.

## Risico's

1. ~~**Firewall uit.**~~ Opgelost in #8. Wat overblijft: poorten die Docker openzet, gaan langs ufw heen. Een nieuwe container met een gepubliceerde poort is dus meteen open. Publiceer daarom alleen via Caddy.
2. ~~**SSH met wachtwoord aan, en geen fail2ban.**~~ Opgelost in #8.
3. **Geen zichtbare database-back-ups.** Dit geldt voor Kindstem. Voor deze app regelt P11 het (#16).
4. **Eén Caddy voor alles.** Een fout in de Caddyfile kan alle sites van Kindstem tegelijk platleggen. Wijzigen kan alleen met een kopie vooraf en `caddy validate`.
5. **Geen swap.** Bij een geheugenpiek stopt Linux een proces. Met 9 GiB vrij is de kans klein.
6. **Ruimte door oude images:** ongeveer 8 GB images en 4 GB bouwcache zijn op te ruimen. Dat laten we zoals het is: opruimcommando's raken alle containers (P07, Nooit).

## Vragen aan Loes

1. ~~**Caddy (beslispunt #7)**~~: besloten, de app komt achter de bestaande Caddy (zie hierboven).
2. ~~**Firewall en SSH**~~: besloten (Loes, 4 december 2026). Loes logt alleen vanaf haar eigen computer in op de server, en de sleutel daarop werkt al. Bij #8 gebeurt daarom het volgende, met na elke stap een controle van Kindstem:
   1. SSH met wachtwoord gaat uit;
   2. fail2ban gaat aan;
   3. ufw gaat aan, met alle poorten die nu open staan (22, 80, 443, 2222, 25, 465, 587, 993).

   Inloggen op de websites, de mail en Forgejo blijft zoals het is. De noodingang is de console in het OVH-paneel.
3. ~~**Back-ups van OVH**~~: Loes weet niet van back-ups of snapshots bij OVH (4 december 2026). We gaan ervan uit dat er geen zijn. Voor deze app regelen P11 en #16 dagelijkse database-back-ups, met een kopie buiten de server (beslispunt #3). Of Kindstem en de server als geheel een back-up krijgen, beslist Loes los van deze app; dat kan bijvoorbeeld met de back-upoptie in het OVH-paneel.
