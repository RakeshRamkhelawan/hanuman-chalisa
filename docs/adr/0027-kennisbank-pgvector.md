# 0027. Kennisbank voor de gids met zoeken op betekenis (pgvector)

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes

## Context

De gids krijgt nu per vraag alleen de inhoud van het huidige vers mee. Loes wil dat nieuwe documentatie (commentaren, essays, eigen lesteksten) direct bruikbaar is voor de gids, al in versie 1. Bij meer bronnen past niet alles in één vraag; de app moet eerst zoeken welke stukken relevant zijn.

## Besluit

Optie 2: een map `kennis/` in de repository met Markdown-documenten (met verplichte kop), en zoeken op betekenis met pgvector in de bestaande PostgreSQL. Vectoren via Mistral Embed (EU, 1024 dimensies). Verbanden met verzen, personen, episodes en thema's uit de kop worden in een eenvoudige tabel vastgelegd. Alleen goedgekeurde documenten met een toegestane licentie worden gebruikt; kennis komt alleen via een pull request met akkoord van Loes in de app (P18). De skill is de eerste inhoud.

## Overwogen alternatieven

- Alleen zoeken op woorden (PostgreSQL full-text): eenvoudiger, maar mist vragen die anders zijn geformuleerd.
- Volledige kennisgraaf (bijv. Neo4j / GraphRAG): krachtig, maar een extra zwaar onderdeel op een gedeelde server met meer onderhoud en beveiliging; te zwaar voor deze omvang.
- Losse map op de server zonder versiebeheer: geen controle over wat de gids "weet", kwetsbaar voor misleidende teksten.
- Sandbox: alleen nodig als de AI code uitvoert; de gids leest alleen.

## Gevolgen

Extra onderdelen: pgvector-extensie in de database, app `kennis`, importcommando, zoekstap in de gids, procedure P18. Integrale auteursrechtelijk beschermde werken mogen niet in de kennisbank; alleen samenvattingen met bron, eigen tekst, publiek domein of met toestemming. Kosten voor embeddings zijn verwaarloosbaar en vallen binnen het maandbudget.
