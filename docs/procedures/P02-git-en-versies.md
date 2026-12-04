# P02 — Git, takken en versies

**Doel:** de geschiedenis is overzichtelijk, elke wijziging is terug te draaien en `main` is altijd goedgekeurd.
**Eigenaar:** Loes · **Uitvoerder:** Claude · **Hoort bij:** ADR 0012

## Takken

| Tak | Gebruik |
| --- | --- |
| `main` | Alleen goedgekeurde stand. Nooit direct op werken. |
| `stap-NN-naam` | Een bouwstap, bijv. `stap-03-server`, `stap-08-ai-gids` |
| `docs/onderwerp` | Alleen documentatie, bijv. `docs/procedures` |
| `fix/omschrijving` | Herstel van een fout na livegang |
| `onderhoud/JJJJ-MM` | Maandelijkse onderhoudsronde (P13) |

## Commitberichten

- Nederlands, eerste regel max. ~70 tekens, in de gebiedende of beschrijvende vorm: `Aanmeldformulier met toestemmingsvinkje toegevoegd`.
- Daaronder kort waarom, als dat niet vanzelf spreekt.
- Elke commit van Claude eindigt met de Co-Authored-By-regel.
- Nooit: wachtwoorden, sleutels, `.env`, database-dumps, echte gebruikersgegevens.

## Samenvoegen

1. Alleen na uitdrukkelijk akkoord van Loes (P01, stap 8).
2. Samenvoegen met `--no-ff`, zodat de stap als geheel zichtbaar blijft; in de omschrijving: "Akkoord gegeven door Loes op [datum]".
3. De tak blijft bestaan tot de volgende stap klaar is, daarna mag hij weg.

## Versienummers

- Schema: `MAJOR.MINOR.PATCH` (bijv. `1.0.0`).
  - PATCH: herstel zonder nieuwe functies.
  - MINOR: nieuwe functie, niets bestaands breekt.
  - MAJOR: grote wijziging (bijv. groepen voor meerdere leraren).
- Versie 1.0.0 = de eerste livegang (stap 10).
- Elke live-versie krijgt een Git-tag `v1.0.0` op `main`, gezet bij het uitrollen naar productie (P10).
- `CHANGELOG.md` in de hoofdmap: per versie in gewone taal wat er veranderd is, nieuwste bovenaan.

## Noodgeval

Is er per ongeluk een geheim gecommit: direct melden, het geheim **vervangen** (niet alleen verwijderen uit Git, want het staat in de geschiedenis) volgens P08, daarna de geschiedenis opschonen.
