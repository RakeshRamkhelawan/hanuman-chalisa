# 0019. Backend: modulaire monoliet met service-laag en cron

- **Status:** Geaccepteerd; het deel over de cron-container is vervangen door ADR 0033
- **Datum:** 2026-12-04
- **Besloten door:** Loes

## Context

De app heeft veel samenhangende onderdelen (accounts, inhoud, leerpad, reflecties, gids, begeleiding, privacy) maar weinig gebruikers (tot 100 in het eerste jaar). Achtergrondtaken zijn eenvoudig: mails versturen, inactieve accounts opruimen, back-ups.

## Besluit

Eén Django-project met afgebakende apps, elk met lagen: models, selectors (lezen, altijd gefilterd op eigenaar), services (alle logica en rechtencontrole), dunne views, forms en templates. Achtergrondtaken als Django-beheercommando's in een cron-container; e-mail via een eenvoudige wachtrij in de database.

## Overwogen alternatieven

- Microservices: veel te zwaar voor deze omvang.
- Alles in views: snel te bouwen, maar rechtencontrole raakt verspreid en is lastig te testen.
- Celery met Redis voor taken: extra onderdelen om te beheren, niet nodig bij deze omvang.

## Gevolgen

Overzichtelijk en goed testbaar; rechtencontrole op voorspelbare plekken. Bij sterke groei kan een takenserver later worden toegevoegd (nieuw ADR).
