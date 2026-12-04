# P02 — Git, takken en versies

**Doel:** de geschiedenis is overzichtelijk, elke wijziging is terug te draaien en `main` is altijd goedgekeurd.
**Eigenaar:** Loes · **Uitvoerder:** Claude · **Hoort bij:** ADR 0026

## Takken

Per issue een eigen tak: `soort/nummer-korte-naam`.

| Tak | Gebruik |
| --- | --- |
| `main` | Alleen goedgekeurde stand. Werk komt er alleen via een pull request; de hook in `.githooks/pre-push` weigert elke push naar `main`. |
| `bouw/nummer-naam` | Bouwen of inrichten, bijv. `bouw/8-server-inrichten` |
| `docs/nummer-naam` | Alleen documentatie, bijv. `docs/1-werkwijze-issues` |
| `fix/nummer-naam` | Herstel van een fout, bijv. `fix/71-wachtwoord-reset` |
| `harnas/naam` | Het agentharnas: `CLAUDE.md`, `.claude/`, hooks |
| `onderhoud/JJJJ-MM` | Maandelijkse onderhoudsronde (P13), zonder issue |

De hook zet je in een nieuwe kloon aan met `git config core.hooksPath .githooks`.

## Commitberichten

- Nederlands, eerste regel max. ~70 tekens, in de gebiedende of beschrijvende vorm: `Aanmeldformulier met toestemmingsvinkje toegevoegd`.
- Daaronder kort waarom, als dat niet vanzelf spreekt.
- Nooit: wachtwoorden, sleutels, `.env`, database-dumps, echte gebruikersgegevens.

## Samenvoegen

1. Alleen na uitdrukkelijk akkoord van Loes (P01, stap 8).
2. Via de pull request, met een merge-commit, zodat het issue als geheel zichtbaar blijft. Onderwerp: "Samenvoegen: [titel] (#nummer)"; omschrijving: "Akkoord gegeven door Loes op [datum]".
3. De tak blijft bestaan tot het volgende issue van dezelfde bouwstap klaar is, daarna mag hij weg.

## Versienummers

- Schema: `MAJOR.MINOR.PATCH` (bijv. `1.0.0`).
  - PATCH: herstel zonder nieuwe functies.
  - MINOR: nieuwe functie, niets bestaands breekt.
  - MAJOR: grote wijziging (bijv. groepen voor meerdere leraren).
- Versie 1.0.0 = de eerste livegang (stap 10).
- Elke live-versie krijgt een Git-tag `v1.0.0` op `main`, gezet bij het uitrollen naar productie (P10).
- `CHANGELOG.md` in de hoofdmap: per versie in gewone taal wat er veranderd is, nieuwste bovenaan.

## Noodgeval

Is er per ongeluk een geheim gecommit: direct melden, het geheim **vervangen** (niet alleen verwijderen uit Git, want het staat in de geschiedenis) volgens P08, daarna de geschiedenis opschonen. Opschonen vraagt een geforceerde push naar `main`, die de hook en de grenzen van Claude tegenhouden: Loes voert die zelf uit, met `--no-verify`, nadat Claude de stappen heeft uitgelegd.

## Wijzigingen

| Datum | Wijziging |
| --- | --- |
| 2026-12-04 | Eerste versie |
| 2026-12-04 | Tak en pull request per issue, samenvoegen via de pull request, pre-push-hook; Co-Authored-By-regel geschrapt (ADR 0026) |
