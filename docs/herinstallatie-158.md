# Draaiboek: nieuwe installatie met versleutelde schijf (#158)

Waarom en hoe: ADR 0040. Dit draaiboek is eenmalig. Wat erna blijft, komt in `docs/server.md`, P07 en P13.

**Regel:** niets wordt gewist voordat de kopie buiten de server compleet is en klopt met de controlesommen, en de snapshot bij OVH er staat. Elke stap die iets wist, vraagt vooraf een akkoord van Loes in de chat.

## Wat er terug moet komen (inventaris van 10 december 2026)

| Onderdeel | Waar | Hoe terug |
| --- | --- | --- |
| Forgejo (SQLite, 1 repository, 1 gebruiker, SSH op 2222), runner, Caddy met certificaten | `/home/ubuntu/forgejo/` | tar terugzetten, `docker compose up -d` |
| Kindstem: werkkopie met 31 wijzigingen buiten git, `node_modules`, gebouwde sites | `/home/ubuntu/kindstem/` | tar terugzetten (niet opnieuw bouwen) |
| Mail: docker-mailserver, Roundcube, 2 accounts, DKIM-sleutel, wachtwoordbestanden | `/home/ubuntu/mail/` | tar terugzetten |
| hanumanchalisa test: werkkopie, `.env`, back-ups, logs | `/srv/hanumanchalisa/` | tar terugzetten |
| Docker-volumes: database Kindstem (PostgreSQL 17.11), database test, controle, evaluatie, runner | `/var/lib/docker/volumes/` | tar met `--numeric-owner`, met Docker gestopt |
| Images (12 containers, deels `latest` en lokaal gebouwd) | Docker | `docker save` en `docker load`: exact dezelfde versies |
| Gebruikers `hanuman` (104/110) en `hanuman-app` (10001); `ubuntu` in groep `docker` | `/etc/passwd` | eerst aanmaken, dan pas de tar terugzetten |
| SSH: sleutels van de server, `10-hanumanchalisa.conf`, de sleutel van `ubuntu` | `/etc/ssh/`, `~ubuntu/.ssh` | terugzetten; zelfde vingerafdrukken |
| Firewall (ufw, 8 poorten), fail2ban (sshd), automatische updates (zonder herstart) | `/etc/` | opnieuw instellen zoals in de nulmeting |
| Timers `hanuman-*@test`, logrotate | `/etc/systemd/system/`, `/etc/logrotate.d/` | uit `deploy/` van de repository, `enable --now` |

## Stappen

### A. Vooraf (alles draait nog)

1. **Loes:** de optie snapshot bestellen bij de VPS (OVH-console, tabblad Overzicht, Back-up).
2. **Loes:** een wachtzin maken in Bitwarden, map "hanumanchalisa": vijf of zes gewone woorden in kleine letters met spaties ertussen, zonder cijfers of andere tekens (de generator van Bitwarden: "Wachtzin", scheidingsteken een spatie, geen hoofdletters, geen cijfer). Typ hem vooraf zichtbaar achter `login:` in de KVM-console en vergelijk teken voor teken: de console laat tekens weg (cijfers, koppelteken).
3. **Claude:** een proefdraai op een tijdelijke tweede VPS, als Loes die bestelt: sjabloon, reddingsmodus, versleutelen, ontgrendelen in de KVM-console, en het terugzetten van de kopie tot alle containers gezond zijn. Daarna gaat die VPS weer weg.
4. **Samen:** een onderhoudsvenster van een halve dag afspreken.

### B. Kopie maken (begin van het venster: alles gaat uit)

1. Nulmeting met `deploy/server/controle.sh` terwijl alles draait: `voor.txt`. Dan alle containers stoppen behalve de twee databases, en opnieuw meten: `voor-gestopt.txt`. Daaruit tellen alleen de regels van de databases, want er schrijft niets meer. Dan `pg_dumpall` van beide databases als extra kopie, en ook de databases stoppen.
2. `STOP=1 deploy/server/kopie-maken.sh`: dumps, `docker save` van alle images, en tar van `/home/ubuntu`, `/srv/hanumanchalisa`, `/var/lib/docker/volumes` (met Docker gestopt), `/etc` en `/root`, met `SHA256SUMS`.
3. Alles naar de computer van Loes kopiëren, met sha256-controlesommen, en de sommen daar nalopen. De kopie bevat geheimen (`.env`, mailwachtwoorden, DKIM). Ze blijft alleen staan tot de afronding (stap F).
4. **Loes:** snapshot maken in de OVH-console.

### C. Nieuwe installatie (akkoord van Loes vooraf, in een eigen vraag)

1. **Loes:** VPS opnieuw installeren met Ubuntu 26.04, met de publieke SSH-sleutel van deze computer.
2. **Loes:** opstarten in de reddingsmodus. Inloggen met het wachtwoord uit de mail van OVH, en één opdracht plakken die de publieke sleutel van Claude toevoegt.

### D. Versleutelen (in de reddingsmodus)

1. **Claude:** `deploy/server/redding-voorbereiden.sh`: bestandssysteem van de rootpartitie controleren en 64 MiB verkleinen (`e2fsck`, `resize2fs`). Het script toont de opdracht voor Loes.
2. **Loes:** één opdracht plakken: `cryptsetup reencrypt --encrypt --type luks2 --reduce-device-size 32M` op de rootpartitie. Die vraagt tweemaal de wachtzin.
3. **Claude:** `deploy/server/redding-inrichten.sh`, nadat de opdracht van Loes de schijf ook heeft geopend (derde keer de wachtzin). In chroot: `cryptsetup-initramfs` installeren, `crypttab` en `fstab` naar het nieuwe apparaat, `console=ttyS0 console=tty1` (tty1 als laatste, dus hoofdconsole), `update-initramfs -u -k all` en `update-grub`.
4. Normaal herstarten. **Loes** ontgrendelt in de KVM-console, in haar eigen browser (in de ingebouwde browser van de app komt typen niet aan). Claude controleert `lsblk -f` en `cryptsetup status`.

Lessen uit de proef op een tijdelijke VPS (10 december 2026):

- Versleutelen, inrichten en ontgrendelen werken; 38 GiB versleutelen duurde 2 minuten.
- Zet geen `rd.retry` op de opstartregel: daarmee gaf de vraag om de wachtzin het na een minuut op, en liep de VPS vast. Zonder wacht hij onbeperkt (5 minuten getest).
- In de reddingsmodus heet de VPS-schijf `sdb` (de reddingsschijf is `sda`); de scripts zoeken daarom op label, niet op naam.
- De KVM-console neemt cijfers alleen aan via het numerieke toetsenblok: de echte wachtzin bestaat daarom alleen uit kleine letters en koppeltekens, zonder cijfers. (Op 10 december bleek dat ook het koppelteken van de gewone toetsen wegvalt; zie "Uitvoering".)
- Ubuntu 26.04 bouwt de initramfs met dracut; de controle in het script kijkt daarom met `lsinitrd`.
- Terugzetten duurde 4 minuten; de meting daarna was gelijk aan de echte server, op de timers (uit in proefstand) en tijdelijke snelheidstellers na. Inloggen, leerpad, vers D1 en `git ls-remote` over SSH 2222 werkten.
- De blokkade van uitgaand verkeer stond eerst open: iptables weigerde de regel, en het script slikte die fout. Nu blokkeert het op de netwerkkaart naar buiten en stopt het als een testcontainer toch naar buiten komt. In die tijd ging er niets naar buiten: geen mail afgeleverd, geen taak van Kindstem uitgevoerd.
- De Forgejo-runner meldt zich bij `git.kindstem.nl`, de echte Forgejo; in proefstand stopt het script hem.

### E. Terugzetten

Stappen 1 tot en met 5 doet `deploy/server/terugzetten.sh`. Met `PROEF=1` (proef-VPS) blokkeert het nieuwe uitgaande verbindingen van de containers, en blijven de timers uit. Zo kan een kopie van Kindstem of de mail op de proef-VPS niets naar echte mensen sturen.

1. Pakketten zoals voorheen: `docker.io`, `docker-compose-v2`, `fail2ban`, `qemu-guest-agent`. Daarna gebruikers en groepen met dezelfde nummers, SSH-sleutels van de server en de SSH-instellingen.
2. Docker stoppen, volumes terugzetten (`--numeric-owner`), Docker starten, images laden.
3. Mappen terugzetten, eigenaars en rechten controleren.
4. Compose-projecten starten: eerst `forgejo`, want Caddy heeft het vaste adres 172.30.53.2 in `hanumanchalisa-web` (ADR 0038). Start de app eerder, dan pakt die dat adres en start Caddy niet (gezien in de proef). Daarna `hanuman-test`, `kindstem` en `mail`. De netwerken maakt het script vooraf uit `netwerken.txt`.
5. ufw, fail2ban, automatische updates (zonder herstart), timers en logrotate.
6. Nameting met `controle.sh` als `na.txt`, en `diff voor.txt na.txt`. Alleen `schijf` en `luks` mogen verschillen: die tonen nu de versleuteling. De regels van de databases moeten gelijk zijn aan `voor-gestopt.txt`, en wel direct na het starten, voordat timers of bezoekers iets schrijven. Elk ander verschil wordt hersteld.
7. Werkende proef: inloggen op test met een tijdelijke student en de rooktest, de hersteltest van de database, Forgejo `git ls-remote` over HTTPS en over SSH op 2222, een mail tussen de twee mailaccounts, de sites van Kindstem.

### F. Afronden

1. Loes kijkt zelf of Kindstem, de mail en Forgejo werken zoals ze gewend is.
2. **Akkoord van Loes:** snapshot verwijderen, en de kopie op haar computer verwijderen.
3. `docs/server.md`, P07 en P13 bijwerken. V14.2.4 op voldaan in de ASVS-checklist. ADR 0040 op Aanvaard.

## Terugweg

- **Iets misgegaan vóór stap D4:** snapshot terugzetten in de OVH-console. Dan is de server terug zoals in de nulmeting.
- **Iets misgegaan na stap D4:** ook dan de snapshot terugzetten. Of verder herstellen vanuit de kopie, als de oorzaak duidelijk en klein is. Loes kiest.

## Uitvoering 10 december 2026: teruggedraaid

Stap B tot en met D3 gingen goed: de kopie (1,8 GB, controlesommen in orde), een snapshot met alles gestopt (16:36), de nieuwe installatie, het versleutelen van 98 GiB (3 minuten) en het inrichten. Bij D4 mislukte het ontgrendelen in de KVM-console vier keer: na de wachtzin volgde `Failed to start systemd-cryptsetup`.

Wat vaststaat:

- De wachtzin in Bitwarden klopte: in de reddingsmodus gaf `cryptsetup open --test-passphrase` (geplakt) een geslaagde test.
- De initramfs was compleet: `crypttab`, `dm-crypt`, `cryptsetup`, geen afwijkende toetsenbordindeling.
- In de KVM-console komen letters en spaties aan, met een paar seconden vertraging. Het koppelteken van de gewone toetsen valt weg. Daarom paste de eerste wachtzin niet. Met een nieuwe wachtzin met spaties (via `luksChangeKey`) mislukte het toch, om een reden die niet is vastgesteld.

Op Loes' akkoord is de snapshot teruggezet. Daarna zijn de projecten in de vaste volgorde gestart. De meting was gelijk aan `voor.txt`, op drie dingen na: twee hulptabellen die bij het starten opschonen (`pgboss` van Kindstem en `kern_snelheidsteller` van test), en één mislukte bewaking direct na het opstarten (DNS nog niet klaar), die daarna slaagde. Sites, Forgejo (SSH-sleutel op 2222 gelijk) en de mailpoorten werken. Alle sites lagen van ongeveer 16:00 tot 19:00 stil.

Voor een nieuwe poging: eerst op de proef-VPS uitzoeken waarom het ontgrendelen faalt, zonder Loes, en alleen met letters en spaties. Overweeg ontgrendelen over SSH in de initramfs: daar werkt plakken wel.
