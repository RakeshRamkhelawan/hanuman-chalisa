# 0031. Back-ups: versleuteld met age, gestart door een timer, gemeld via Better Stack

- **Status:** Geaccepteerd
- **Datum:** 2026-12-05
- **Besloten door:** Loes

## Context

P11 vraagt een dagelijkse, versleutelde back-up naar onwisbare opslag bij OVH (besluit #3), 7 dagen lokaal en een melding bij mislukken. E7 §10 noemt daarvoor de cron-container en een e-mail aan Loes. De cron-container (#18) en e-mail (Brevo) bestaan nog niet, en productie ook niet. P11 noemt geen manier van versleutelen.

## Besluit

- **Versleutelen met age**, met een klassiek X25519-sleutelpaar (`age-keygen -pq=false`): age 1.2 uit Debian kent de post-kwantumsleutels van age 1.4 nog niet. De openbare sleutel staat in `compose.yml` (niet geheim) en kan alleen versleutelen; de geheime sleutel staat alleen in Bitwarden en op een offline kopie. Een indringer op de server kan oude back-ups dus niet lezen. De dump gaat van `pg_dump` rechtstreeks door age en staat nooit onversleuteld op schijf.
- **Uploaden met `curl --aws-sigv4`** naar de bucket `hanumanchalisa-backups` (Frankfurt), met `Content-MD5` zoals Object Lock vraagt. De sleutel van de server mag alleen `s3:PutObject`. Geen extra Python-bibliotheek.
- **Script `app/backup.py`** in het app-image, met `pg_dump` 17, age en curl erbij. Het draait als dienst `backup` in `compose.yml` (profiel `beheer`, alleen op afroep), op het interne netwerk voor de database en op `web` voor de opslag.
- **Gestart door een systemd-timer op de server** (`deploy/systemd/hanuman-backup@.timer`), elke nacht om 03:30. Bij #18 bekijken we of dit naar de cron-container gaat.
- **Melding via een heartbeat in Better Stack**: bij succes roept het script het heartbeat-adres aan, bij een fout `<adres>/fail`. Blijft de melding uit, ook als het script helemaal niet draait, dan mailt Better Stack Loes.
- **Tot de livegang een back-up van test**, in afwijking van P11: daar staan alleen testgegevens, en zo werkt de hele keten al echt. Bij de livegang komt de timer voor `prod` erbij.
- **Hersteltest** met `deploy/hersteltest.sh`: Loes geeft de geheime sleutel via een verborgen invoer; terugzetten gebeurt in een tijdelijke database zonder netwerk die daarna verdwijnt.

## Overwogen alternatieven

- **GPG met een wachtwoord:** dan staat het wachtwoord op de server en kan een indringer de back-ups ontsleutelen.
- **Wachten op de cron-container (#18):** dan draait er tot die tijd geen back-up.
- **E-mail bij een fout:** kan pas met Brevo, en meldt niets als het script helemaal niet start.

## Gevolgen

Het app-image wordt ongeveer 15 MB groter. Zonder de geheime sleutel uit Bitwarden of de offline kopie is geen enkele back-up meer te lezen: die sleutel kwijtraken is hetzelfde als alle back-ups kwijtraken. De server kan back-ups toevoegen, maar niet lezen, lijsten of wissen. OVH telt alle gebruikers van het project als eigenaar, dus alleen een uitdrukkelijk verbod werkt: daarom verbiedt het beleid lezen en wissen met naam (`deploy/ovh/backup-beleid.json`); de maandelijkse controle (P13) kijkt in het OVH-paneel.
