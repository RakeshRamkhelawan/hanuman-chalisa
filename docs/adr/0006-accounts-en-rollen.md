# 0006. Accounts: e-mail en wachtwoord, e-mailbevestiging, twee rollen

- **Status:** Geaccepteerd; het deel over rollen is vervangen door [0035](0035-meerdere-leraren.md)
- **Datum:** 2026-12-04
- **Besloten door:** Loes

## Context

Studenten komen via verschillende kanalen binnen en melden zich zelf aan. Loes is de enige leraar en de enige eigenaar.

## Besluit

Aanmelden met e-mail en wachtwoord, met verplichte e-mailbevestiging en wachtwoordherstel via Brevo. Twee rollen: student en leraar (= beheerder). De leraarsrol wordt alleen op de server toegekend, nooit via de app. Minimumleeftijd 16 jaar.

## Overwogen alternatieven

- Inloggen met Google of Facebook: extra afhankelijkheid en extra gegevensuitwisseling.
- Alleen op uitnodiging: past niet bij de open kanalen.
- Groepen en meerdere leraren: niet nodig in versie 1.

## Gevolgen

Eenvoudig en vertrouwd voor studenten. Bij een tweede leraar is een nieuwe ADR nodig voor groepen.
