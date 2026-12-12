# 0025. Bescherming tegen aanvallen en misbruik van de gids

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes

## Context

Loes wil zo goed mogelijk voorkomen dat de app gehackt wordt of dat gebruikers de AI-gids misbruiken. Volledige onkwetsbaarheid bestaat niet; het doel is aanvallen onaantrekkelijk maken, ze snel opmerken en de schade beperken. ASVS niveau 2 (ADR 0020) dekt de applicatie al breed; aanvullend zijn maatregelen nodig tegen nepaccounts, aanvallen op de server, vernietiging van back-ups en misbruik van de gids (kosten, kwetsende inhoud, onderwerpvreemd gebruik, omzeilen van de opdracht).

## Besluit

Aanvullend op E4:

- **Nepaccounts:** aanmelden afremmen per IP-adres en een onzichtbaar lokveld; geen externe captcha (privacy).
- **Server:** automatisch blokkeren bij herhaalde aanvallen (fail2ban of gelijkwaardig), snelheidslimieten in Caddy, maandelijkse ZAP-scan.
- **Back-ups:** opslag met versiebeheer en verwijderbeveiliging; de server kan alleen toevoegen.
- **Gids:** inhoudsfilter met Mistral Moderation op vraag en antwoord (veilig falen); de gids blijft bij het onderwerp; limieten per student, voor nieuwe accounts, per vers per dag en voor alle studenten samen; signalering met tijdelijke schorsing, waarbij Loes alleen soort en aantal ziet en nooit de tekst; gebruiksregels in de voorwaarden.

Uitwerking: E1 (FR-ACC-12, FR-OPN-05, FR-GDS-11 t/m 14), E4 (SEC-AUT-12, SEC-GDS, SEC-SRV, SEC-DAT-05), E7, P07, P11, P13, P16.

## Overwogen alternatieven

- Externe captcha (bijv. van Google): effectief, maar stuurt gegevens van bezoekers naar een derde partij.
- Loes leest gesprekken mee bij verdenking: effectiever bij beoordeling, maar strijdig met de belofte dat gesprekken privé zijn (ADR 0008).
- Een eigen woordenlijst als filter: eenvoudig te omzeilen en veel valse meldingen.

## Gevolgen

Extra onderdelen om te bouwen en te testen in stap 3, 4 en 8, en een extra afhankelijkheid van Mistral (moderatie). Bij uitval van de moderatie is de gids tijdelijk niet beschikbaar. De limieten zijn startwaarden; Loes stelt ze bij op basis van de maandelijkse cijfers (P13).
