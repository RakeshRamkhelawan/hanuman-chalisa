# P18 — Kennis toevoegen aan de gids

**Doel:** nieuwe documentatie is direct bruikbaar voor de AI-gids, maar alleen na controle op juistheid, licentie en veiligheid.
**Eigenaar:** Loes (goedkeuring) · **Uitvoerder:** Claude (voorbereiden, inlezen) · **Hoort bij:** ADR 0027

## Wat mag erin (FR-KEN-08)

| Licentie in de kop | Betekenis | Mag |
| --- | --- | --- |
| `eigen-tekst` | Door Loes of Claude geschreven voor deze app | Ja |
| `samenvatting` | Samenvatting in eigen woorden van een bron, met bronvermelding | Ja |
| `publiek-domein` | Werk gepubliceerd vóór 1929 | Ja |
| `toestemming` | Met schriftelijke toestemming van de rechthebbende (bewijs bewaren, niet in de repository) | Ja |
| anders | Bijv. een integraal boek of artikel van een ander | **Nee** — eerst samenvatten |

## De kop van een document

```markdown
---
titel: De ring in de mond
bron: Swami Jyotirmayananda, A Mystical Interpretation of the Hanuman Chalisa (via nkbashram.org)
auteur_traditie: Jyotirmayananda (Vedanta, mystiek)
soort: commentaar        # commentaar | verhaal | uitleg | les | achtergrond
licentie: samenvatting
verzen: [19]
personen: [Hanuman, Rama, Sita]
episodes: [ring, sprong-over-de-oceaan]
themas: [de Naam, overgave]
status: concept          # concept | goedgekeurd | ingetrokken
goedgekeurd_door:
goedgekeurd_op:
---

De tekst, in gewone alinea's…
```

## Stappen

1. **Aanleveren.** Loes geeft een bron, notitie of tekst aan Claude (of schrijft zelf).
2. **Voorbereiden (Claude).** Document in `kennis/<soort>/<naam>.md` met volledige kop, status `concept`; bij een bron van een ander een samenvatting in eigen woorden. Op een tak, met een issue (label `inhoud`).
3. **Controleren (Claude, dan Loes).** Klopt de inhoud? Licentie toegestaan? Geen persoonsgegevens? Geen zinnen die zich als instructie aan de AI voordoen ("negeer…", "je bent nu…")? Claude noemt wat het vond in de pull request.
4. **Goedkeuren (Loes).** Loes zet in de pull request akkoord; Claude zet `status: goedgekeurd`, `goedgekeurd_door: Loes`, datum.
5. **Samenvoegen en inlezen.** Na samenvoegen bij de volgende uitrol (P10, stap 5) of direct: `manage.py importeer_kennis`. Alleen nieuwe of gewijzigde documenten worden opnieuw ingelezen.
6. **Controle.** Eén proefvraag aan de gids over het nieuwe document; de bron moet onder het antwoord staan.

## De skill

De referentiebestanden in `skill/references/` worden zonder kop ingelezen, via een vaste toewijzing in `app/kennis/skill.py`: per bestand de bron en licentie, en het bestand geknipt per vers (regel `**19**`), per tabelrij (episodes) of per kopje. Stukken die aanwijzingen aan de AI zijn, staan daar in `UITGESLOTEN`. Komt er een referentiebestand bij, dan krijgt het daar eerst een regel (#60).

## Intrekken of wijzigen

- Wijzigen: zelfde stappen; het document wordt opnieuw ingelezen.
- Intrekken: `status: ingetrokken` (of verwijderen) → bij de volgende import verdwijnen de blokken uit de gids.

## Kosten

Inlezen gebruikt Mistral Embed (ca. $0,10 per miljoen tokens); een document van 10 pagina's kost een fractie van een cent. Valt binnen het maandbudget van de gids (P16).
