# 0005. Docker Compose en Caddy, naast Kindstem op één OVH-server

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes (met Rakesh)

## Context

Er is al een OVH-server waarop Kindstem draait. Een tweede server kost extra geld; de twee apps mogen elkaar niet raken.

## Besluit

De app draait met Docker Compose in eigen containers (app, database) op dezelfde server. Caddy verdeelt het verkeer per domein en regelt https-certificaten automatisch. Een test- en een live-omgeving met dezelfde opzet.

## Overwogen alternatieven

- Tweede server: duurder, wel strikte scheiding.
- Alles direct op de server installeren: moeilijker te scheiden van Kindstem en moeilijker terug te draaien.

## Gevolgen

Goedkoop en reproduceerbaar. Vooraf controleren dat geheugen en schijfruimte voor beide apps volstaan. Kindstem wordt niet aangeraakt; als er al een webserver voor Kindstem draait, wordt eerst samen met Loes besloten hoe Caddy daarnaast komt.
