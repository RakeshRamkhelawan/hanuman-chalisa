#!/bin/bash
# Kopie van de hele server voor de herinstallatie (#158, draaiboek B). Draait als root.
#   zonder optie: proefkopie terwijl alles draait (de databases ook als pg_dumpall)
#   STOP=1:       echte kopie; eerst alle containers en Docker stoppen
# Uitvoer: /var/tmp/kopie158/ met tar-bestanden, images, dumps en SHA256SUMS. Geen geheimen in de uitvoer.
set -euo pipefail
DOEL=/var/tmp/kopie158
rm -rf "$DOEL"
install -d -m 700 "$DOEL"
cd "$DOEL"

echo "== dumps van de databases"
docker exec kindstem-db pg_dumpall -U beheer | zstd -q -o kindstem.sql.zst
docker exec hanuman-test-db-1 sh -c 'pg_dumpall -U "$POSTGRES_USER"' | zstd -q -o hanuman-test.sql.zst

echo "== images (op naam en tag, zodat compose ze herkent)"
docker images --format '{{.Repository}}:{{.Tag}}' | grep -v '<none>' | sort > images.txt
# shellcheck disable=SC2046
docker save $(cat images.txt) | zstd -q -T0 -o images.tar.zst
docker ps --format '{{.Names}} {{.Image}}' | sort > containers.txt
docker network inspect hanumanchalisa-web kindstem-netwerk -f '{{.Name}} internal={{.Internal}} {{range .IPAM.Config}}{{.Subnet}}{{end}}' > netwerken.txt

if [ "${STOP:-0}" = 1 ]; then
  echo "== alles stoppen"
  for p in /home/ubuntu/mail /home/ubuntu/kindstem /home/ubuntu/forgejo /srv/hanumanchalisa/test; do
    (cd "$p" && docker compose stop) </dev/null
  done
  systemctl stop 'hanuman-*@test.timer'
  systemctl stop docker.socket docker.service
fi

echo "== mappen"
tar --xattrs --acls -cpf - -C / home/ubuntu | zstd -q -T0 -o home.tar.zst
tar --xattrs --acls -cpf - -C / srv/hanumanchalisa | zstd -q -T0 -o srv.tar.zst
tar --xattrs --acls --numeric-owner -cpf - -C / var/lib/docker/volumes | zstd -q -T0 -o volumes.tar.zst
tar --xattrs --acls -cpf - -C / etc root | zstd -q -T0 -o etc-root.tar.zst

sha256sum ./*.zst ./*.txt > SHA256SUMS
ls -la "$DOEL"
du -sh "$DOEL"
