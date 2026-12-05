#!/bin/bash
# Hersteltest (P11, ADR 0031): de nieuwste lokale back-up ontsleutelen, terugzetten in een tijdelijke
# database zonder netwerk, vergelijken met de draaiende database en daarna alles opruimen.
# Gebruik op de server, door Loes (zij heeft de geheime sleutel):
#   sudo bash /srv/hanumanchalisa/test/deploy/hersteltest.sh test
set -euo pipefail
OMGEVING=${1:?geef de omgeving: test of prod}
MAP=${HERSTEL_MAP:-/srv/hanumanchalisa/backups}
IMAGE=hanumanchalisa-app:$OMGEVING
LIVE=${HERSTEL_LIVE:-hanuman-$OMGEVING-db-1}  # beide alleen anders bij een proef op de eigen computer
TIJDELIJK=hanuman-hersteltest
# Per tabel het aantal rijen; de cachetabel verandert bij elk verzoek en telt niet mee.
TELLING="SELECT table_name || '=' || (xpath('/row/n/text()', query_to_xml(format('SELECT count(*) AS n FROM %I.%I', table_schema, table_name), false, true, '')))[1]::text FROM information_schema.tables WHERE table_schema = 'public' AND table_name <> 'cache' ORDER BY 1"
EXTENSIE="SELECT extname || ' ' || extversion FROM pg_extension WHERE extname = 'vector'"

BESTAND=$(ls -1t "$MAP/$OMGEVING"-*.dump.age | head -1)
echo "Back-up: $(basename "$BESTAND") ($(stat -c %s "$BESTAND") bytes)"
# De hele notitie uit Bitwarden mag geplakt worden: alleen de regel met de sleutel telt.
echo "Plak de notitie met de geheime back-upsleutel (je ziet niets) en druk op Enter:"
SLEUTEL=""
while IFS= read -rs REGEL; do
  REGEL=$(printf '%s' "$REGEL" | tr -d '[:space:]')
  case $REGEL in AGE-SECRET-KEY-1*) SLEUTEL=$REGEL; break ;; esac
done
[ -n "$SLEUTEL" ] || { echo "Geen regel met AGE-SECRET-KEY-1 gevonden."; exit 1; }
echo "Sleutel ontvangen."
begin=$(date +%s)

trap 'docker rm -f "$TIJDELIJK" >/dev/null 2>&1 || true' EXIT
docker run -d --rm --name "$TIJDELIJK" --network none -e POSTGRES_PASSWORD="$(openssl rand -hex 16)" \
  pgvector/pgvector:0.8.2-pg17 >/dev/null
for _ in $(seq 1 60); do docker exec "$TIJDELIJK" psql -U postgres -tAc 'SELECT 1' >/dev/null 2>&1 && break; sleep 1; done
sleep 3  # het image start PostgreSQL na de eerste inrichting nog één keer opnieuw
docker exec "$TIJDELIJK" createdb -U postgres herstel

# De sleutel gaat via stdin naar age, in een container zonder netwerk; nooit als argument of bestand.
printf '%s\n' "$SLEUTEL" | docker run --rm -i --network none --read-only -v "$MAP:/backups:ro" "$IMAGE" \
  bash -c 'IFS= read -r K; age --decrypt --identity <(printf "%s\n" "$K") "/backups/$0"' "$(basename "$BESTAND")" \
  | docker exec -i "$TIJDELIJK" pg_restore -U postgres --dbname herstel --no-owner --exit-on-error
unset SLEUTEL

terug=$(docker exec "$TIJDELIJK" psql -U postgres -d herstel -tAc "$TELLING")
live=$(docker exec "$LIVE" psql -U hanuman -d hanuman -tAc "$TELLING")
echo "Extensie teruggezet: $(docker exec "$TIJDELIJK" psql -U postgres -d herstel -tAc "$EXTENSIE")"
echo "Tabellen en rijen (teruggezet):"; echo "$terug" | sed 's/^/  /'
duur=$(( $(date +%s) - begin ))
if [ "$terug" = "$live" ]; then
  echo "HERSTELTEST GESLAAGD in $duur seconden: zelfde tabellen en aantallen als de draaiende database."
else
  echo "VERSCHIL met de draaiende database (kan kloppen als er na de back-up iets is veranderd):"
  diff <(echo "$terug") <(echo "$live") || true
  echo "HERSTELTEST NIET GELIJK in $duur seconden"; exit 1
fi
