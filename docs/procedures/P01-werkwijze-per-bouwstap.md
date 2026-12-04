# P01 — Werkwijze per bouwstap

**Doel:** elke bouwstap verloopt op dezelfde, controleerbare manier.
**Eigenaar:** Loes · **Uitvoerder:** Claude · **Hoort bij:** ADR 0011, 0012

## Wanneer

Bij elke bouwstap uit de blauwdruk (stap 2 t/m 10) en bij elke latere wijziging aan de app.

## Stappen

1. **Opdracht vastleggen.** Claude schrijft de opdracht uit met het sjabloon hieronder en Loes bevestigt die voordat er code komt.
2. **Tak maken.** Volgens P02, bijvoorbeeld `stap-04-accounts`.
3. **Bouwen in kleine delen.** Na elk deel draaien de tests; Claude legt elk werkend deel vast met een commit.
4. **Controleren.** `make check` (P03) moet volledig groen zijn. Niet groen = niet pushen.
5. **Uitrollen naar test.** Volgens P10, alleen naar test.hanumanchalisa.nl.
6. **Handmatig testen.** Loes doorloopt de testscenario's van die stap (P04) en noteert per scenario: goed / fout + wat er gebeurde.
7. **Verslag.** Claude levert het stapverslag (sjabloon hieronder).
8. **Akkoord.** Loes zegt "akkoord" of geeft feedback. Bij feedback: terug naar stap 3.
9. **Samenvoegen.** Na akkoord voegt Claude de tak samen met `main` (P02).
10. **Documentatie bijwerken.** Volgens P06: blauwdruk, ADR's, procedures en `CLAUDE.md`.

## Sjabloon: opdracht

```text
Stap:            [nummer en naam uit de bouwvolgorde]
Context:         [wat er al is, welke ADR's gelden]
Taak:            [wat er gebouwd wordt, concreet]
Eisen:          [eisnummers uit docs/eisen, zie E6 per bouwstap]
Randvoorwaarden: [beveiliging, privacy, toegankelijkheid, stijl]
Klaar als:       [acceptatiecriteria uit de blauwdruk + testscenario's]
Niet veranderen: [wat buiten deze stap valt; altijd: Kindstem]
Oplevering:      [code + tests + testscenario's + verslag]
```

## Sjabloon: stapverslag

```text
Stap:                 [nummer en naam]
Tak / commits:        [naam tak, korte lijst commits]
Wat is gebouwd:       [in gewone taal]
Eisen gedekt:         [uit make eisen: x van y, ontbrekende genoemd]
Uitkomst make check:  [tests x/x geslaagd; Bandit, pip-audit, Gitleaks: geen bevindingen / bevindingen + besluit]
Testomgeving:         [adres, testaccounts]
Testscenario's Loes:  [lijst met uitkomst]
Bekende beperkingen:  [wat nog niet kan]
Gewijzigde documenten:[blauwdruk / ADR / procedures]
Vraag aan Loes:       akkoord om samen te voegen?
```

## Definitie van klaar (voor elke stap)

- [ ] Acceptatiecriteria uit de blauwdruk gehaald
- [ ] Alle eisen van deze stap (E6) hebben een test of bewijs en zijn groen
- [ ] Alle tests groen, nieuwe functies hebben tests
- [ ] `make check` volledig groen
- [ ] Draait op de testomgeving
- [ ] Loes heeft de testscenario's doorlopen en akkoord gegeven
- [ ] Documentatie bijgewerkt (P06)
- [ ] Geen geheimen in code of commits

## Wijzigingen

| Datum | Wijziging |
| --- | --- |
| 2026-12-04 | Eerste versie |
| 2026-12-04 | Startpunt vervangen door `CLAUDE.md` in de repository |
