# 0040. Versleutelde schijf (LUKS) door een nieuwe installatie, ontgrendelen in de KVM-console

- **Status:** Voorgesteld. De eerste uitvoering op 10 december 2026 is teruggedraaid: het ontgrendelen in de KVM-console mislukte (zie `docs/herinstallatie-158.md`, "Uitvoering").
- **Datum:** 2026-12-10
- **Besloten door:** Loes

## Context

De schijf van de OVH-server is niet versleuteld: gewone ext4 op `sda1` (#153, ASVS V14.2.4, SEC-DAT-03). Op 9 december 2026 koos Loes voor versleutelen. Kindstem mag daarbij opnieuw opgebouwd worden. Versleuteling beschermt de gegevens als iemand de schijf of een kopie ervan in handen krijgt (bij OVH, een afgedankte schijf, een snapshot). Tegen een aanvaller op de draaiende server helpt ze niet.

Het uitzoekwerk staat in #158. De VPS draait op OpenStack, start met BIOS en heeft een aparte, onversleutelde `/boot`. OVH biedt voor een VPS geen eigen ISO of eigen image. Wel kun je opnieuw installeren met een OVH-sjabloon, een reddingsmodus gebruiken, een KVM-console in de browser openen en een snapshot maken.

## Besluit

Een nieuwe installatie, en daarna versleutelen:

1. Alle gegevens, images en instellingen gaan eerst naar een kopie buiten de server, met controlesommen. OVH maakt een snapshot van de hele schijf als terugweg.
2. OVH installeert Ubuntu 26.04 opnieuw vanuit het sjabloon.
3. In de reddingsmodus wordt de rootpartitie van het nog lege systeem versleuteld met LUKS2 (`cryptsetup reencrypt --encrypt`). Daarna komen `cryptsetup-initramfs` en `crypttab` erin, en zet de opstartregel `tty1` als hoofdconsole. Zo verschijnt de vraag om de wachtzin in de KVM-console.
4. Alles wordt teruggezet: dezelfde images (via `docker save` en `docker load`, niet opnieuw opgehaald of gebouwd), dezelfde volumes, mappen, systeemdiensten, SSH-sleutels van de server en firewall.
5. `deploy/server/controle.sh` meet voor en na. Elk verschil wordt verklaard of hersteld voordat de nieuwe installatie af is.

**Ontgrendelen:** na elke herstart typt Loes de wachtzin in de KVM-console van OVH. De wachtzin bestaat uit gewone woorden in kleine letters met spaties, zonder cijfers of leestekens: de console neemt cijfers alleen via het numerieke toetsenblok aan (proef #158), en laat het koppelteken van de gewone toetsen weg (10 december). Hij staat in Bitwarden. Claude kan niet ontgrendelen: de wachtzin komt niet in de chat. Automatisch herstarten na updates blijft uit. Een herstart gebeurt in een afgesproken venster.

## Overwogen alternatieven

- **Versleutelen op de plek, zonder nieuwe installatie:** kan technisch ook, met dezelfde stap in de reddingsmodus op het bestaande systeem. Loes koos voor een schone installatie.
- **Een eigen installatie met een eigen ISO of debootstrap:** geen officiële route bij OVH voor een VPS. Netwerk en cloud-init moet je dan zelf goed krijgen. Meer risico dan het sjabloon.
- **Alleen de gegevens op een versleutelde extra schijf:** de server start dan zonder hulp. Maar het kost een extra schijf, alle gegevens moeten verhuizen, en het systeem zelf (logs, images) blijft onversleuteld.
- **Automatisch ontgrendelen met clevis/tang of SSH in de initramfs (dropbear):** tang vraagt een tweede server die alleen dit adres toelaat. Dropbear zet een extra SSH-dienst open. Kan later, als herstarten met de hand lastig blijkt.

## Gevolgen

- Na een herstart blijven alle diensten op deze server uit tot Loes ontgrendelt: hanumanchalisa, Kindstem, Forgejo en de mail. Andere mailservers proberen het enkele dagen opnieuw, dus er gaat geen mail verloren. Better Stack meldt de storing.
- Een herstart vraagt nu altijd Loes. In P13 (maandelijks onderhoud) staat de herstart als afspraak met haar.
- De snapshot bij OVH is onversleuteld. Na de controle en het akkoord van Loes wordt hij verwijderd, net als de kopie buiten de server.
- V14.2.4 staat daarna op voldaan in de ASVS-checklist.
