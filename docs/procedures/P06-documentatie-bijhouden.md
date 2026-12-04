# P06 — Documentatie bijhouden en besluiten wijzigen

**Doel:** documenten en werkelijkheid lopen nooit uit elkaar.
**Eigenaar:** Loes · **Uitvoerder:** Claude · **Hoort bij:** ADR 0001

## Welk document is leidend

| Document | Plaats | Leidend voor |
| --- | --- | --- |
| Blauwdruk | Claude-document "Blauwdruk hanumanchalisa.nl" | Wat we bouwen en alle besluiten |
| Kopie blauwdruk | `docs/blauwdruk.md` | Kopie bij de code; volgt het Claude-document |
| ADR's | `docs/adr/` | Waarom een technisch besluit zo is |
| Procedures | `docs/procedures/` | Hoe we iets doen |
| Startpunt | Project "hanuman chalisa", `claude/startpunt.md` | Snelle oriëntatie voor elke nieuwe chat, stand van zaken |
| Skill | `skill/` en de geïnstalleerde skill | Bron van de leerinhoud (zie P15) |
| Changelog | `CHANGELOG.md` | Wat er per versie veranderd is |

## Wanneer bijwerken

- **Na elke bouwstap:** stand van zaken in het startpunt; blauwdruk en procedures als er iets anders is gegaan dan beschreven.
- **Bij een nieuw of gewijzigd technisch besluit:** nieuw ADR (nooit een oud ADR herschrijven; het oude krijgt status "Vervangen door 00xx").
- **Bij een gewijzigde werkwijze:** de procedure aanpassen, met datum onderaan in "Wijzigingen".
- **Bij een release:** `CHANGELOG.md`.

## Een besluit veranderen

1. Loes geeft aan wat ze anders wil.
2. Claude zoekt op welke documenten dit raakt (blauwdruk, ADR's, procedures) en noemt de gevolgen.
3. Loes beslist.
4. Claude past alles in één keer aan op een `docs/…`-tak; blauwdruk-tabel Besluiten krijgt de nieuwe regel.
5. Akkoord en samenvoegen volgens P02.

## Wijzigingen

| Datum | Wijziging |
| --- | --- |
| 2026-12-04 | Eerste versie |
