# P01 — Werkwijze per issue

**Doel:** elk issue verloopt op dezelfde, controleerbare manier, en Loes ziet op het bord waar alles staat.
**Eigenaar:** Loes · **Uitvoerder:** Claude · **Hoort bij:** ADR 0011, 0026, 0028

## Wanneer

Bij elk issue: de taken van de bouwstappen 3 t/m 10 en elke latere wijziging aan de app of de documentatie.

## Het bord

| Kolom | Wat er staat |
| --- | --- |
| Te doen | Open issues die nog niet zijn ingepland |
| Deze iteratie | Wat in de lopende iteratie valt (gevuld door Claude, bijgestuurd door Loes) |
| Bezig | Waar nu aan gewerkt wordt: **maximaal 2** tegelijk |
| Ter beoordeling | Pull request staat open en wacht op test en akkoord van Loes |
| Klaar | Samengevoegd, issue gesloten |

Beslispunten (`beslispunt`) en taken van Loes (`taak-loes`) lopen door dezelfde kolommen.

## Een iteratie (maximaal 5 dagen)

1. **Begin.** Claude zet de issues van de lopende mijlpaal in Deze iteratie, in volgorde van afhankelijkheid (ADR 0028); Loes stuurt bij als ze iets wil verschuiven. De beslispunten van de iteratie legt Claude meteen in één keer voor.
2. **Werken in twee sporen.** Er lopen steeds twee issues: één dat Loes nodig heeft (server, DNS, beslissingen) en één dat niemand nodig heeft (lokaal bouwen). Wacht het ene op Loes, dan loopt het andere door. Pull requests die op elkaar bouwen worden pas geopend als de vorige is samengevoegd.
3. **Testmoment.** Eén keer per dag loopt Loes de kolom Ter beoordeling in één keer door.
4. **Einde.** Claude geeft een kort overzicht: wat klaar is, wat doorschuift en waarom, en de lessen voor het harnas. Een iteratie mag korter zijn als alles eerder klaar is.

## Stappen per issue

1. **Opdracht controleren.** Het issue is de opdracht (sjabloon `.github/ISSUE_TEMPLATE/bouwopdracht.md`). Is iets onduidelijk of ontbreekt een onderdeel, dan legt Claude de aangevulde opdracht voor en bevestigt Loes die voordat er code komt. Het issue gaat naar Bezig.
2. **Tak maken.** Volgens P02, bijvoorbeeld `bouw/8-server-inrichten`.
3. **Bouwen in kleine delen.** Na elk deel draaien de tests; Claude legt elk werkend deel vast met een commit.
4. **Controleren.** `make check` (P03) moet volledig groen zijn. Niet groen = niet pushen.
5. **Uitrollen naar test.** Als er iets draait: volgens P10, alleen naar test.hanumanchalisa.nl.
6. **Pull request.** Claude opent een pull request met het stapverslag (sjabloon `.github/pull_request_template.md`) en "Closes #nummer" (GitHub kent alleen Engelse sleutelwoorden). Het issue gaat naar Ter beoordeling.
7. **Testen.** Claude test volgens ADR 0036: lokaal in de ingebouwde browser, op test via de container met een testaccount, en bij de gids met de evaluatievragen. Het testverslag staat in de pull request.
8. **Akkoord.** Loes zegt "akkoord" of geeft feedback. Bij feedback: terug naar stap 3.
9. **Samenvoegen.** Na akkoord voegt Claude de pull request samen (P02). GitHub sluit het issue; het gaat naar Klaar.
10. **Documentatie bijwerken.** Volgens P06: blauwdruk, ADR's, procedures en `CLAUDE.md`.

## Einde van een bouwstap

Als alle issues van een mijlpaal klaar zijn, loopt Claude de acceptatiecriteria van die bouwstap uit de blauwdruk nog één keer in samenhang na, op de testomgeving, en meldt de uitkomst aan Loes. Pas dan is de bouwstap klaar en wordt de mijlpaal gesloten.

## Definitie van klaar (voor elk issue)

- [ ] Alle punten onder "Klaar als" in het issue gehaald
- [ ] Alle eisen van dit issue (E6) hebben een test of bewijs en zijn groen
- [ ] Alle tests groen, nieuwe functies hebben tests
- [ ] `make check` volledig groen
- [ ] Draait op de testomgeving (als er iets draait)
- [ ] Claude heeft getest (testverslag in de pull request) en Loes heeft akkoord gegeven
- [ ] Documentatie bijgewerkt (P06), inclusief de lessen voor het harnas
- [ ] Geen geheimen in code of commits

## Wijzigingen

| Datum | Wijziging |
| --- | --- |
| 2026-12-04 | Eerste versie |
| 2026-12-04 | Startpunt vervangen door `CLAUDE.md` in de repository |
| 2026-12-04 | Werkwijze per issue met kanbanbord en iteraties (ADR 0026); sjablonen naar `.github/` |
| 2026-12-04 | "Closes #" in plaats van "Sluit #", zodat GitHub het issue zelf sluit |
| 2026-12-04 | Claude vult de iteraties, twee sporen, één testmoment per dag (ADR 0028) |
