# 0021. Taal: Nederlands, voorbereid op Engels

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes

## Context

De doelgroep is nu Nederlandstalig. Later wil Loes mogelijk ook een Engelse versie.

## Besluit

Versie 1 is volledig Nederlands. Alle teksten van de app (knoppen, meldingen, e-mails) staan vanaf het begin in Django-vertaalbestanden (gettext), niet vast in code of templates. Leerinhoud (vertaling, lagen) heeft in het datamodel een taalveld, nu alleen 'nl'. Code en technische namen zijn Engels; documentatie en commitberichten Nederlands.

## Overwogen alternatieven

- Alleen Nederlands zonder voorbereiding: later vertalen betekent alles nalopen.
- Meteen tweetalig: dubbel werk aan inhoud vóór er vraag naar is.

## Gevolgen

Kleine extra moeite nu; later kan Engels worden toegevoegd zonder de app om te bouwen. URL's blijven Nederlands; bij een Engelse versie komt er een taalvoorvoegsel (nieuw ADR).
