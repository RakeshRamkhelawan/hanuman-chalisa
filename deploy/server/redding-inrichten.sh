#!/bin/bash
# Reddingsmodus, stap D3 van het draaiboek (#158): het versleutelde systeem laten opstarten met een
# vraag om de wachtzin in de KVM-console. Vooraf heeft Loes de schijf geopend als /dev/mapper/root_crypt.
# Draait als root in de reddingsmodus. Bevat geen geheimen: crypttab krijgt alleen de UUID.
set -euo pipefail
M=/mnt/vps

[ -e /dev/mapper/root_crypt ] || { echo "root_crypt is niet open; eerst de opdracht van Loes"; exit 1; }
LUKS=$(cryptsetup status root_crypt | awk '/device:/{print $2}')
LUKSUUID=$(blkid -s UUID -o value "$LUKS")
SCHIJF=/dev/$(lsblk -dno PKNAME "$LUKS")  # -d: anders telt root_crypt als tweede regel mee
BOOT=$(lsblk -lpno NAME,LABEL "$SCHIJF" | awk '$2=="BOOT"{print $1}')
UEFI=$(lsblk -lpno NAME,LABEL "$SCHIJF" | awk '$2=="UEFI"{print $1}')
echo "luks=$LUKS ($LUKSUUID) schijf=$SCHIJF boot=$BOOT uefi=$UEFI"

mkdir -p "$M"
mount /dev/mapper/root_crypt "$M"
mount "$BOOT" "$M/boot"
[ -n "$UEFI" ] && mount "$UEFI" "$M/boot/efi"
for d in dev dev/pts proc sys run; do mount --bind "/$d" "$M/$d"; done
opruimen() {
  [ -e "$M/etc/resolv.conf.158" ] && mv -f "$M/etc/resolv.conf.158" "$M/etc/resolv.conf"
  for d in run sys proc dev/pts dev boot/efi boot ""; do umount "$M/$d" 2>/dev/null || true; done
}
trap opruimen EXIT

# DNS in de chroot: tijdelijk die van de reddingsmodus; de oorspronkelijke link komt terug bij opruimen.
mv "$M/etc/resolv.conf" "$M/etc/resolv.conf.158"
cp /etc/resolv.conf "$M/etc/resolv.conf"

echo "root_crypt UUID=$LUKSUUID none luks,discard" > "$M/etc/crypttab"
# tty1 als laatste: dan is de KVM-console de hoofdconsole en komt de vraag om de wachtzin daar.
# Geen rd.retry: daarmee gaf de vraag om de wachtzin het na een minuut op; zonder wacht hij onbeperkt (proef #158).
echo 'GRUB_CMDLINE_LINUX_DEFAULT="console=ttyS0 console=tty1"' > "$M/etc/default/grub.d/90-luks-console.cfg"

chroot "$M" apt-get update -qq
chroot "$M" env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq cryptsetup-initramfs
chroot "$M" update-initramfs -u -k all
chroot "$M" update-grub

echo "== controle"
# Ubuntu 26.04 bouwt de initramfs met dracut (lsinitrd); oudere versies met initramfs-tools (lsinitramfs).
inhoud=$(chroot "$M" sh -c 'i=$(ls -t /boot/initrd.img-* | head -1); if command -v lsinitrd >/dev/null; then lsinitrd "$i"; else lsinitramfs "$i"; fi')
grep -qE 'etc/crypttab|cryptroot/crypttab' <<< "$inhoud" && echo "initramfs: crypttab aanwezig" || { echo "FOUT: geen crypttab in de initramfs"; exit 1; }
grep -qE 'bin/systemd-cryptsetup|sbin/cryptsetup' <<< "$inhoud" && echo "initramfs: cryptsetup aanwezig" || { echo "FOUT: geen cryptsetup in de initramfs"; exit 1; }
grep -q 'console=ttyS0 console=tty1' "$M/boot/grub/grub.cfg" && echo "grub: tty1 is hoofdconsole" || { echo "FOUT: consolevolgorde niet in grub.cfg"; exit 1; }
! grep -q 'rd.retry' "$M/boot/grub/grub.cfg" || { echo "FOUT: rd.retry in grub.cfg"; exit 1; }
cat "$M/etc/crypttab"
