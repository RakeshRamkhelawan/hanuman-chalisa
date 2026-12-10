#!/bin/bash
# Reddingsmodus, stap D1 van het draaiboek (#158): de rootpartitie van de VPS controleren en 64 MiB
# kleiner maken, zodat LUKS2 er een kop van 32 MiB voor kan zetten. Draait als root in de reddingsmodus.
set -euo pipefail

command -v cryptsetup >/dev/null || { apt-get update -qq && apt-get install -y -qq cryptsetup-bin; }
cryptsetup --version

eigen=$(findmnt -n -o SOURCE /)
ROOT=$(blkid -t LABEL=cloudimg-rootfs -o device | grep -vx "$eigen" || true)
[ "$(echo "$ROOT" | grep -c .)" = 1 ] || { echo "Niet precies één rootpartitie van de VPS gevonden: '$ROOT'"; exit 1; }
findmnt -rn -S "$ROOT" >/dev/null && { echo "$ROOT is gekoppeld; eerst ontkoppelen"; exit 1; }
echo "rootpartitie van de VPS: $ROOT ($(lsblk -no SIZE "$ROOT"))"

e2fsck -f -y "$ROOT"
grootte_k=$(( $(blockdev --getsize64 "$ROOT") / 1024 ))
resize2fs "$ROOT" "$(( grootte_k - 65536 ))K"
e2fsck -f -n "$ROOT"

echo
echo "Klaar. Loes plakt nu deze opdracht; hij vraagt drie keer de wachtzin (twee keer bij het versleutelen, een keer bij het openen):"
echo "cryptsetup reencrypt --encrypt --type luks2 --reduce-device-size 32M $ROOT && cryptsetup open $ROOT root_crypt"
