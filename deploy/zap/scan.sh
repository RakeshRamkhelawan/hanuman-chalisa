#!/usr/bin/env bash
# Lokale OWASP ZAP-aanvalsscan (P03, P13, SEC-SRV-03): de app met productie-instellingen in een
# eigen dockernetwerk, drie rondes (zonder account, student, leraar). Geen echte mails: de timer
# die de wachtrij verstuurt draait lokaal niet. Draai vanuit Git Bash in de hoofdmap van de repo,
# met hanuman-dev-db aan. Rapporten komen in de map die je meegeeft (standaard ./zap-uit).
set -euo pipefail
export MSYS_NO_PATHCONV=1  # Git Bash: paden in de container niet omzetten
UIT="${1:-zap-uit}"
mkdir -p "$UIT"
UIT_WIN="$(cd "$UIT" && pwd -W 2>/dev/null || pwd)"
HIER_WIN="$(cd deploy/zap && pwd -W 2>/dev/null || pwd)"

docker build -q -t hanumanchalisa-app:zap . >/dev/null
docker exec hanuman-dev-db createdb -U hanuman hanuman_zap 2>/dev/null || true
docker network create zapnet >/dev/null 2>&1 || true
docker network connect zapnet hanuman-dev-db 2>/dev/null || true
docker rm -f zap-app >/dev/null 2>&1 || true
docker run -d --name zap-app --network zapnet --network-alias app \
  -v "$HIER_WIN/instellingen.py:/app/config/settings/zap.py:ro" \
  -v "$HIER_WIN/accounts.py:/tmp/accounts.py:ro" \
  -e DJANGO_SETTINGS_MODULE=config.settings.zap \
  -e DJANGO_SECRET_KEY="$(openssl rand -base64 48)" \
  -e DJANGO_ALLOWED_HOSTS=app,localhost \
  -e DJANGO_CSRF_TRUSTED_ORIGINS=http://app:8000 \
  -e DATABASE_URL=postgres://hanuman:hanuman@hanuman-dev-db:5432/hanuman_zap \
  hanumanchalisa-app:zap >/dev/null
for _ in $(seq 60); do docker exec zap-app python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/gezond')" 2>/dev/null && break; sleep 2; done
docker exec zap-app python manage.py importeer_inhoud >/dev/null
CSRF="$(openssl rand -hex 16)"  # vaste csrftoken: ZAP stuurt elke keer dezelfde cookie mee

RONDES="${2:-anoniem student leraar}"  # bijvoorbeeld alleen: leraar
for ROL in $RONDES; do
  AUTH=()
  if [ "$ROL" != anoniem ]; then
    # vlak voor de ronde: een leraarssessie vervalt na 30 minuten stilte (SEC-SES-04)
    SESSIES="$(docker exec zap-app sh -c 'python manage.py shell < /tmp/accounts.py' | grep -E '^(student|leraar) ')"
    SLEUTEL="$(echo "$SESSIES" | awk -v r="$ROL" '$1 == r {print $2}')"
    AUTH=(-e ZAP_AUTH_HEADER=Cookie -e "ZAP_AUTH_HEADER_VALUE=sessionid=$SLEUTEL; csrftoken=$CSRF" -e ZAP_AUTH_HEADER_SITE=app)
  fi
  echo "== ronde $ROL"
  docker run --rm --network zapnet -e ROL="$ROL" "${AUTH[@]}" \
    -v "$HIER_WIN/plan.yaml:/zap/plan.yaml:ro" -v "$UIT_WIN:/zap/wrk:rw" \
    ghcr.io/zaproxy/zaproxy:stable zap.sh -cmd -autorun /zap/plan.yaml > "$UIT/log-$ROL.txt" 2>&1
done

echo "== serverfouten (500) in de app tijdens de scan"
docker logs zap-app 2>&1 | grep -c '"gebeurtenis": "500' || true
docker rm -f zap-app >/dev/null
echo "== bevindingen per ronde (risico: naam, aantal)"
for ROL in $RONDES; do
  echo "-- $ROL"
  python -I -c "
import json, sys
for site in json.load(open(sys.argv[1], encoding='utf-8'))['site']:
    for a in site['alerts']:
        print(f\"  {a['riskdesc']}: {a['name']} ({a['count']})\")
" "$(cygpath -w "$UIT" 2>/dev/null || echo "$UIT")/rapport-$ROL.json"  # Python onder Windows kent geen /c/-pad
done
