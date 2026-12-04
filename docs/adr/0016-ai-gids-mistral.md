# 0016. AI-gids in versie 1 met Mistral Small 4 via het EU-endpoint

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes (met Rakesh)

## Context

Loes wil dat studenten bij elk vers vragen kunnen stellen aan een AI-gids. Vragen kunnen persoonlijk zijn (geloofsbeleving). Kosten moeten laag en voorspelbaar blijven. Catalogusprijzen (december 2026, per miljoen tokens): Mistral Small 4 $0,15 / $0,60, Mistral Large 4 $0,70 / $2,10, Claude Haiku 5.5 $0,10 / $0,50. Bij ca. 4.000 tokens invoer en 400 uitvoer per vraag kost 1.000 vragen per maand met Mistral Small 4 rond $0,85.

## Besluit

De AI-gids komt in versie 1 (bouwstap 8) en gebruikt Mistral Small 4 via het EU-endpoint (ca. 10% toeslag). De server stuurt de vraag mee met de inhoud van dat vers uit de skill; de gids antwoordt alleen op basis daarvan, citeert geen eigen versie van de tekst en zegt het als iets niet in de bron staat. Aparte toestemming bij eerste gebruik, een daglimiet per student en een maandbudget bij Mistral. Gesprekken privé bij de student (0008). Antwoorden als platte tekst. Geen medisch of crisisadvies; bij zulke vragen verwijst de gids naar hulp.

## Overwogen alternatieven

- Claude Haiku 5.5: iets goedkoper, maar Amerikaanse aanbieder; Loes kiest voor een Europese partij.
- OVH AI Endpoints: zelfde Europese omgeving, maar het modelaanbod wisselt snel (Mistral-modellen werden in 2026 uitgefaseerd).
- Mistral Large 4: betere antwoorden, ca. 4x duurder; terugvaloptie als Small 4 inhoudelijk tekortschiet.
- Geen AI-gids in versie 1: eenvoudiger, maar niet wat Loes wil.

## Gevolgen

Extra verwerker (verwerkersovereenkomst met Mistral, nagaan dat API-gegevens niet voor training worden gebruikt), een extra geheim op de server en extra tests (toestemming, limiet, toegang). Klaar als Loes twintig testvragen goed beoordeelt en de gids geen versteksten verzint. Prijzen kunnen wijzigen; bij een andere keuze komt er een nieuw ADR.
