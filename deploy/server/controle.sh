#!/bin/bash
# Controle van de hele server (#158): draai vóór en na een herinstallatie en vergelijk de uitvoer.
# Alleen lezen. Geeft regels "sleutel: waarde" zonder geheimen; een verschil is iets om na te gaan.
# Gebruik (lokaal, Git Bash): ssh ubuntu@git.kindstem.nl 'sudo bash -s' < deploy/server/controle.sh > voor.txt
set -uo pipefail

regel() { printf '%s: %s\n' "$1" "$2"; }

# Schijf en versleuteling
regel "schijf" "$(lsblk -no NAME,FSTYPE,MOUNTPOINTS | tr -s ' ' | grep -v '^loop' | tr '\n' ';')"
regel "luks" "$(for d in $(lsblk -lno NAME,TYPE | awk '$2=="crypt"{print $1}'); do cryptsetup status "$d" | awk '/type:|cipher:/{printf "%s ", $2}'; done)"
regel "os" "$(. /etc/os-release; echo "$PRETTY_NAME")"

# Systeem: gebruikers, SSH, firewall, fail2ban
regel "gebruiker hanuman" "$(id hanuman 2>&1)"
regel "gebruiker hanuman-app" "$(id hanuman-app 2>&1)"
regel "gebruiker ubuntu" "$(id ubuntu 2>&1)"
regel "sshd" "$(sshd -T 2>/dev/null | grep -E '^(passwordauthentication|permitrootlogin|kbdinteractiveauthentication) ' | tr '\n' ' ')"
regel "ssh-hostsleutels" "$(for f in /etc/ssh/ssh_host_*_key.pub; do ssh-keygen -lf "$f" | awk '{print $2}'; done | sort | tr '\n' ' ')"
regel "ufw" "$(ufw status | awk 'NR>4 && NF {print $1}' | sort -u | tr '\n' ' ')"
regel "fail2ban" "$(fail2ban-client status 2>/dev/null | awk -F: '/Jail list/{print $2}' | tr -d ' \t')"
regel "automatische updates" "$(grep -h 'Unattended-Upgrade "' /etc/apt/apt.conf.d/20auto-upgrades)"
regel "automatisch herstarten" "$(grep -hE '^Unattended-Upgrade::Automatic-Reboot ' /etc/apt/apt.conf.d/* 2>/dev/null || echo 'niet gezet (uit)')"

# Containers en images
regel "containers" "$(docker ps --format '{{.Names}}={{.Status}}' | sed -E 's/Up [^()]*//' | sort | tr '\n' ' ')"
for c in $(docker ps --format '{{.Names}}' | sort); do
  regel "image $c" "$(docker inspect -f '{{.Image}}' "$c" | cut -c8-19)"
done
regel "netwerken" "$(docker network ls --format '{{.Name}}' | sort | tr '\n' ' ')"

# Websites: statuscode via het publieke adres; curl faalt (000) bij een ongeldig certificaat
for site in kindstem.nl www.kindstem.nl git.kindstem.nl api.kindstem.nl portaal.kindstem.nl kind.kindstem.nl \
  hulp.kindstem.nl beheer.kindstem.nl evaluatie.kindstem.nl controle.kindstem.nl webmail.kindstem.nl \
  test.hanumanchalisa.nl; do
  regel "site $site" "$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "https://$site/")"
done
regel "site test /gezond" "$(curl -s --max-time 15 https://test.hanumanchalisa.nl/gezond)"

# Forgejo
regel "forgejo versie" "$(curl -s --max-time 15 https://git.kindstem.nl/api/v1/version)"
regel "forgejo ssh 2222" "$(ssh-keyscan -p 2222 -t ed25519 git.kindstem.nl 2>/dev/null | ssh-keygen -lf - | awk '{print $2}')"
regel "forgejo gebruikers" "$(docker exec -u git forgejo forgejo admin user list 2>/dev/null | tail -n +2 | wc -l)"
regel "forgejo repositories" "$(find /home/ubuntu/forgejo/forgejo_data -name '*.git' -type d -prune 2>/dev/null | wc -l)"

# Mail
regel "mail accounts" "$(docker exec kindstem-mail setup email list 2>/dev/null | grep -c '^\*')"
regel "mail berichten" "$(find /home/ubuntu/mail/docker-data/dms/mail-data -type f \( -path '*/cur/*' -o -path '*/new/*' \) 2>/dev/null | wc -l)"
regel "mail wachtrij" "$(docker exec kindstem-mail postqueue -p 2>/dev/null | tail -1)"
for poort in 465 993; do
  regel "mail tls $poort" "$(echo | timeout 15 openssl s_client -connect kindstem.nl:$poort -servername kindstem.nl -verify_return_error 2>/dev/null | awk '/Verify return code/{print $4,$5; exit}')"
done
regel "mail smtp 25" "$(echo QUIT | timeout 15 openssl s_client -connect kindstem.nl:25 -starttls smtp -verify_return_error 2>/dev/null | awk '/Verify return code/{print $4,$5; exit}')"
regel "mail dkim" "$(find /home/ubuntu/mail/docker-data/dms/config/rspamd -type f -name '*.private' 2>/dev/null | sort | xargs -r sha256sum | awk '{print substr($1,1,12)}' | tr '\n' ' ')"

# Databases: aantal rijen per tabel, als één vingerafdruk plus het totaal. De SQL gaat via stdin.
TELLING="select table_schema || '.' || table_name || '=' || (xpath('/row/c/text()', query_to_xml('select count(*) as c from ' || quote_ident(table_schema) || '.' || quote_ident(table_name), false, true, '')))[1]::text from information_schema.tables where table_schema not in ('pg_catalog', 'information_schema') and table_type = 'BASE TABLE' order by 1;"
k=$(echo "$TELLING" | docker exec -i kindstem-db psql -U beheer -d kindstem -At 2>/dev/null)
regel "kindstem-db tabellen" "$(echo "$k" | grep -c =)"
regel "kindstem-db rijen" "$(echo "$k" | awk -F= '{s+=$2} END {print s}') vingerafdruk $(echo "$k" | sha256sum | cut -c1-12)"
h=$(echo "$TELLING" | docker exec -i hanuman-test-db-1 sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -At' 2>/dev/null)
regel "hanuman-db tabellen" "$(echo "$h" | grep -c =)"
regel "hanuman-db rijen" "$(echo "$h" | awk -F= '{s+=$2} END {print s}') vingerafdruk $(echo "$h" | sha256sum | cut -c1-12)"

# Werkkopieën: commit en lokale wijzigingen (Kindstem heeft wijzigingen buiten git)
for d in /home/ubuntu/kindstem /srv/hanumanchalisa/test; do
  regel "git $d" "$(git -c safe.directory="$d" -C "$d" rev-parse --short HEAD) wijzigingen $(git -c safe.directory="$d" -C "$d" status --porcelain | wc -l) vingerafdruk $(git -c safe.directory="$d" -C "$d" diff HEAD | sha256sum | cut -c1-12)"
done

# Timers van hanumanchalisa en hun laatste uitkomst
for t in backup bewaking inactief mail opruimen; do
  regel "timer $t" "$(systemctl is-enabled hanuman-$t@test.timer) $(systemctl is-active hanuman-$t@test.timer) laatste=$(systemctl show -p Result --value hanuman-$t@test.service)"
done
regel "logrotate" "$(ls /etc/logrotate.d/hanumanchalisa 2>/dev/null)"
regel "back-ups lokaal" "$(ls /srv/hanumanchalisa/backups | wc -l) bestanden"
