#!/bin/bash
# Stap E van het draaiboek (#158): de kopie uit /var/tmp/kopie158 terugzetten op een nieuwe installatie.
# Draait als root op de nieuwe (versleutelde) VPS.
#   PROEF=1: proef-VPS. Containers mogen geen nieuwe verbinding naar buiten maken (geen mail naar echte
#            mensen, geen heartbeat), en de timers blijven uit.
# SSH: de sleutels van de server komen terug. Een terugval zet na 10 minuten de nieuwe weer terug, tenzij
# die met `systemctl stop terugval-ssh.timer` wordt opgeheven na een controle met een nieuwe verbinding.
set -euo pipefail
K=/var/tmp/kopie158
cd "$K"
sha256sum -c --quiet SHA256SUMS && echo "kopie: controlesommen kloppen"

echo "== pakketten"
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq docker.io docker-compose-v2 fail2ban qemu-guest-agent zstd >/dev/null

echo "== gebruikers met dezelfde nummers"
maak_groep() { getent group "$1" >/dev/null && return; getent group "$2" >/dev/null && { echo "FOUT: gid $2 is al van $(getent group "$2" | cut -d: -f1)"; exit 1; }; groupadd -g "$2" ${3:-} "$1"; }
maak_gebruiker() { getent passwd "$1" >/dev/null && return; getent passwd "$2" >/dev/null && { echo "FOUT: uid $2 is al van $(getent passwd "$2" | cut -d: -f1)"; exit 1; }; useradd -u "$2" -g "$3" -d "$4" -s /usr/sbin/nologin -M ${5:-} "$1"; }
maak_groep hanuman 110 --system
maak_gebruiker hanuman 104 110 /srv/hanumanchalisa --system
maak_groep hanuman-app 10001
maak_gebruiker hanuman-app 10001 10001 /nonexistent
usermod -aG docker ubuntu
id hanuman; id hanuman-app; id ubuntu

echo "== oude /etc uitpakken naar een eigen map"
rm -rf /var/tmp/oud && mkdir -p /var/tmp/oud
zstd -dc etc-root.tar.zst | tar -xpf - -C /var/tmp/oud
O=/var/tmp/oud/etc

echo "== SSH, met terugval"
mkdir -p /var/tmp/ssh-nieuw && cp -p /etc/ssh/ssh_host_* /var/tmp/ssh-nieuw/
systemd-run --unit=terugval-ssh --on-active=600 sh -c 'cp -p /var/tmp/ssh-nieuw/ssh_host_* /etc/ssh/ && rm -f /etc/ssh/sshd_config.d/10-hanumanchalisa.conf && systemctl restart ssh'
cp -p "$O"/ssh/ssh_host_* /etc/ssh/
cp -p "$O"/ssh/sshd_config.d/10-hanumanchalisa.conf /etc/ssh/sshd_config.d/
sshd -t && systemctl restart ssh

echo "== automatische updates en fail2ban zoals voorheen"
cp -p "$O"/apt/apt.conf.d/20auto-upgrades "$O"/apt/apt.conf.d/50unattended-upgrades /etc/apt/apt.conf.d/
cp -Rp "$O"/fail2ban/jail.d/. /etc/fail2ban/jail.d/ 2>/dev/null || true
[ -f "$O"/fail2ban/jail.local ] && cp -p "$O"/fail2ban/jail.local /etc/fail2ban/
systemctl enable --now fail2ban && systemctl restart fail2ban

echo "== Docker: volumes, images, netwerken"
systemctl stop docker.socket docker.service
rm -rf /var/lib/docker/volumes
zstd -dc volumes.tar.zst | tar --numeric-owner --xattrs --acls -xpf - -C /
systemctl start docker
zstd -dc images.tar.zst | docker load -q
if [ "${PROEF:-0}" = 1 ]; then
  # Eén -o per regel: "! -o docker0 ! -o br-+" weigert iptables, en zonder foutmelding stond alles open (proef #158).
  uit=$(ip route show default | awk '{print $5; exit}')
  for t in iptables ip6tables; do
    $t -I DOCKER-USER -m conntrack --ctstate NEW -o "$uit" -j DROP
  done
  echo "PROEF: nieuwe uitgaande verbindingen van containers via $uit geblokkeerd"
fi
while read -r naam intern subnet; do
  docker network inspect "$naam" >/dev/null 2>&1 && continue
  [ "$intern" = internal=true ] && docker network create --internal --subnet "$subnet" "$naam" || docker network create --subnet "$subnet" "$naam"
done < netwerken.txt

echo "== mappen"
zstd -dc home.tar.zst | tar --xattrs --acls -xpf - -C /
zstd -dc srv.tar.zst | tar --xattrs --acls -xpf - -C /

echo "== systemd en logrotate"
cp -p "$O"/systemd/system/hanuman-* /etc/systemd/system/
cp -p "$O"/logrotate.d/hanumanchalisa /etc/logrotate.d/
systemctl daemon-reload

echo "== firewall"
ufw --force reset >/dev/null
ufw default deny incoming; ufw default allow outgoing; ufw default deny routed
ufw allow 22/tcp comment 'SSH'
ufw allow 80/tcp comment 'web (Caddy)'
ufw allow 443/tcp comment 'web (Caddy)'
ufw allow 2222/tcp comment 'Forgejo git-ssh'
for p in 25 465 587 993; do ufw allow $p/tcp comment 'mail (Kindstem)'; done
ufw --force enable

echo "== containers starten (zelfde images, niets bouwen)"
# Forgejo (met Caddy) eerst: Caddy heeft het vaste adres 172.30.53.2 in hanumanchalisa-web (ADR 0038);
# start de app eerder, dan pakt die dat adres en start Caddy niet (proef #158).
for p in /home/ubuntu/forgejo /srv/hanumanchalisa/test /home/ubuntu/kindstem /home/ubuntu/mail; do
  (cd "$p" && docker compose up -d --no-build) </dev/null
done

if [ "${PROEF:-0}" = 1 ]; then
  # De runner meldt zich bij git.kindstem.nl, en dat is de echte Forgejo: op de proef niet laten draaien.
  docker stop forgejo-runner >/dev/null
  docker run --rm alpine:3 sh -c 'timeout 5 nc -z 1.1.1.1 53' </dev/null 2>/dev/null \
    && { echo "FOUT: containers komen nog naar buiten"; exit 1; } || echo "PROEF: controle, containers komen niet naar buiten"
  echo "PROEF: timers blijven uit"
else
  for t in backup bewaking inactief mail opruimen; do systemctl enable --now "hanuman-$t@test.timer"; done
fi

sleep 60
docker ps --format '{{.Names}} {{.Status}}' | sort
echo "Klaar. Controleer SSH met een nieuwe verbinding en hef dan de terugval op: systemctl stop terugval-ssh.timer"
