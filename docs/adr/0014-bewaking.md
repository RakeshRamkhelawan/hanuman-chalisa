# 0014. Bewaking via een externe uptime-dienst

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes (met Rakesh)

## Context

Als de site plat ligt, moet iemand dat snel weten. Een bewaker op dezelfde server ziet niet dat de hele server uitvalt.

## Besluit

Een gratis externe uptime-dienst controleert hanumanchalisa.nl en mailt Rakesh bij uitval. Foutlogboek en waarschuwing bij weinig schijfruimte op de server zelf. Maandelijkse onderhoudsronde door Claude, na akkoord van Rakesh.

## Overwogen alternatieven

- Zelf gehoste bewaking (Uptime Kuma) op dezelfde server: ziet geen serveruitval.
- Geen bewaking: storingen worden pas door studenten opgemerkt.

## Gevolgen

Geen kosten. Afhankelijk van een externe dienst; bij keuze van de dienst letten op EU-vestiging of minimale gegevens (alleen de URL).
