# 0028. Iteraties vullen op het kritieke pad, in twee sporen

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes
- **Wijzigt:** 0026 (alleen de iteratieplanning)

## Context

Volgens ADR 0026 stelt Claude per iteratie een selectie voor en kiest Loes. De volgorde ligt echter al vast: de mijlpalen geven de bouwstappen, en binnen een stap bepalen afhankelijkheden de rest (#6 → #7 → #8). Loes wil in 14 dagen klaar zijn (7–20 december, ongeveer 8 uur per dag). De snelheid wordt niet bepaald door het bouwen, maar door de momenten waarop Loes nodig is: beslissen, testen, akkoord op de server.

## Besluit

- **Claude vult de iteraties** op het kritieke pad: de issues van de lopende mijlpaal, in volgorde van afhankelijkheid. Loes stuurt bij als ze iets wil verschuiven.
- **Twee sporen tegelijk**, zodat het maximum van 2 in Bezig altijd benut wordt: één spoor met werk dat Loes nodig heeft (server, DNS, beslissingen), één spoor met werk dat niemand nodig heeft (lokaal bouwen). Wacht het ene spoor op Loes, dan loopt het andere door.
- **Beslispunten aan het begin** van een iteratie, in één keer voorgelegd, zodat geen beslissing later werk blokkeert.
- **Eén vast testmoment per dag:** Loes loopt de kolom Ter beoordeling in één keer door. Claude werkt intussen aan een volgend, onafhankelijk issue.
- **Indeling voor 7–20 december:** iteratie 1 (7–11 dec) stap 3; iteratie 2 (12–16 dec) stap 4 tot en met 6; iteratie 3 (17–20 dec) stap 7 tot en met 10.

De rest van 0026 blijft gelden.

## Overwogen alternatieven

- **Keuzeronde per iteratie (0026):** kost Loes per iteratie een beslismoment over iets wat de mijlpalen al vastleggen.
- **Eén spoor:** Claude staat stil zodra werk op Loes wacht.
- **Testen zodra een pull request klaar is:** onderbreekt Loes vaak; een vast moment per dag bundelt het.

## Gevolgen

- P01 beschrijft het vullen van iteraties, de twee sporen en het testmoment.
- Werk op het spoor zonder Loes kan vooruitlopen op werk dat op haar wacht. Pull requests die op elkaar bouwen worden daarom pas geopend als de vorige is samengevoegd.
- Een vertraging bij een beslissing of test schuift het spoor met Loes op; de planning van 14 dagen hangt daarvan af.
