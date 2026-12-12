# E6 — Traceerbaarheid: van eis naar test

Zo is op elk moment aan te tonen dat elke eis gebouwd én getest is.

## Koppeling

```
Eis (E1–E5)  ──▶  Bouwstap (blauwdruk)  ──▶  Test(s)  ──▶  Stapverslag (P01)
     │
     └──▶  ADR (waarom) en procedure (hoe), waar van toepassing
```

## Regels

1. **Elke eis met prioriteit M of S heeft minstens één automatische test**, of — als dat niet kan — een handmatig scenario (P04) of een vastgelegd bewijs (bijv. configuratie, meting).
2. **Tests verwijzen naar de eis** met een markering:

   ```python
   @pytest.mark.eis("FR-REF-02", "SEC-TOE-03")
   def test_leraar_ziet_geen_niet_gedeelde_reflectie(...):
   ```

3. **Overzicht wordt automatisch gemaakt:** het commando `make eisen` maakt `docs/eisen/dekking.md` met per eis: de tests die hem raken, en de uitkomst. Eisen zonder test staan bovenaan in rood.
4. **Handmatige scenario's** krijgen ook de eisnummers (P04: veld "Eisen").
5. **In elk stapverslag (P01)** staat welke eisen in die stap zijn opgeleverd en of ze allemaal gedekt zijn.
6. **Vóór livegang:** alle M- en S-eisen gedekt en groen; ASVS-checklist (E4) compleet.

## Eisen per bouwstap

| Bouwstap | Eisen |
| --- | --- |
| 2 Prototype | Afgerond als ontwerpcanvas (ADR 0024, E8); bij de bouw zijn E8 en de schermen op het canvas de maatstaf voor elk scherm |
| 3 Server en geraamte | E7 §1–4 en §9–13, E8 §1–3 (tokens, lettertypen), FR-OPN-04, NFR-BES-*, NFR-ONH-06, NFR-KOS-01, NFR-KOS-03, SEC-SRV-01/02, SEC-DAT-05, SEC-HDR-*, SEC-DAT-01/02/03/04, SEC-KET-*, KWA-* (gereedschap ingericht), VND-TEC-* (E9, ADR 0042) |
| 4 Accounts | E7 §5–7 (accounts), FR-ACC-* (incl. ADR 0023, FR-ACC-12), SEC-AUT-12, FR-MAIL-01/02/04 (accountmails), SEC-AUT-*, SEC-SES-*, SEC-TOE-01/04, SEC-LOG-* |
| 5 Inhoud laden | FR-INH-01/02/04, FR-VRS-01, FR-WRD-01, FR-KEN-01/02/03/06/08/09, SEC-KEN-02/03/04 |
| 6 Leerpad | FR-PAD-*, FR-VRS-02/03/05/06/07, FR-VRS-04, FR-OPN-01/02 |
| 7 Reflecties, oefenen, reciteren | FR-REF-*, FR-OEF-*, FR-REC-*, FR-WRD-02, FR-FBK-01, FR-MAIL-03 |
| 8 AI-gids | E7 §8, FR-GDS-* (incl. 11–14), FR-KEN-04/05, SEC-KEN-01, SEC-GDS-*, FR-OPN-05, SEC-INV-05/06, SEC-EXT-*, NFR-PRF-03, NFR-KOS-02 |
| 9 Leraarsomgeving | FR-KEN-07, FR-LER-*, FR-OPD-*, FR-FBK-02, SEC-TOE-02/03 |
| 10 Livegang | SEC-SRV-03, FR-PRV-*, FR-OPN-03, FR-INH-03, NFR-PRF-*, NFR-GBR-*, NFR-PRV-*, E4-verificatie, P14, P17, VND-INH-* (E9) |

Eisen die in elke stap spelen: SEC-INV-01/02/03/04 (invoer en uitvoer), SEC-TOE-05, KWA-*, STD-*, NFR-ONH-*. Zij worden in elke stap opnieuw gecontroleerd.
