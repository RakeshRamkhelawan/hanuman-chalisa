# 0003. Django als framework

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes (met Rakesh)

## Context

De app heeft accounts, rollen, een database, e-mail en een beheerscherm nodig. Loes is geen ontwikkelaar; het onderdeel dat het meest risico draagt (inloggen, wachtwoorden) moet niet zelf gebouwd worden.

## Besluit

Django (Python), in de actuele LTS-versie.

## Overwogen alternatieven

- Next.js met een losse auth-dienst: meer losse onderdelen en meer zelf te bouwen beveiliging.
- Laravel (PHP): vergelijkbaar volwassen, maar Python sluit beter aan bij de rest van het werk.
- Zelf-gehoste Supabase: zwaar om naast Kindstem op één server te draaien.

## Gevolgen

Inloggen, wachtwoordhashing, bescherming tegen CSRF/XSS/SQL-injectie en een beheerscherm zijn ingebouwd. De pagina's worden server-side opgebouwd, wat eenvoudig en goed toegankelijk is. Minder geschikt voor zeer interactieve schermen; waar nodig voegen we kleine stukjes JavaScript toe.
