# P12 — Storingen en bewaking

**Doel:** een storing wordt snel opgemerkt, opgelost en er wordt van geleerd.
**Eigenaar:** Loes · **Uitvoerder:** Claude · **Hoort bij:** ADR 0014

## Bewaking

| Wat | Hoe | Melding aan |
| --- | --- | --- |
| Site bereikbaar (`hanumanchalisa.nl/gezond`) | Gratis externe uptime-dienst, elke 3 minuten | Loes, per e-mail |
| Https-certificaat verloopt binnen 14 dagen | Zelfde dienst | Loes |
| Fouten in de app | Logboek op de server (`/srv/hanumanchalisa/logs/<omgeving>/app.jsonl`, 90 dagen); elk uur gecontroleerd, melding via de heartbeat "Bewaking" in Better Stack (ADR 0032) | Loes, per e-mail van Better Stack |
| Schijfruimte < 15% vrij | Zelfde controle, elk uur | Loes, idem |
| Back-up mislukt | Back-upscript (P11) | Loes |
| AI-gids: maandbudget bijna op | Budgetwaarschuwing bij Mistral (P16) | Loes |

Uptime-dienst: **Better Stack**, gratis plan (besluit #4, Loes, 4 december 2026). Het account staat op naam van Loes, met tweestapsverificatie; de inloggegevens staan in de kluis (P08). Sinds 5 december 2026 controleert een monitor `test.hanumanchalisa.nl/gezond` (elke 3 minuten, e-mail aan Loes; testmelding ontvangen), met de heartbeats "Back-up hanumanchalisa (test)" en "Bewaking hanumanchalisa (test)" (#16, #17). Bij de livegang komen monitor en heartbeats voor `hanumanchalisa.nl` erbij.

## Ernst

| Niveau | Voorbeeld | Reactie |
| --- | --- | --- |
| Hoog | Site plat; studenten zien gegevens van anderen; vermoeden van inbraak | Direct; bij gegevens van anderen of inbraak ook P14 (datalek) |
| Middel | Een functie werkt niet (bijv. AI-gids, mails komen niet aan) | Binnen 1 dag |
| Laag | Schoonheidsfout, trage pagina | Volgende onderhoudsronde |

## Stappen bij een storing

1. **Vaststellen:** wat werkt niet, sinds wanneer, voor wie. Gezondheidscheck en logboek bekijken: `sudo grep '"ERROR"' /srv/hanumanchalisa/logs/<omgeving>/app.jsonl` en `journalctl -u hanuman-bewaking@<omgeving>`.
2. **Stabiliseren:** zo nodig onderhoudsmodus aan, of terugdraaien naar de vorige versie (P10-C).
3. **Oplossen:** via een `fix/…`-tak en P01 (bij hoog niveau mag de handmatige test kort zijn, maar `make check` blijft verplicht).
4. **Communiceren:** bij een storing die studenten merken langer dan een uur: korte melding op de welkomstpagina.
5. **Storingsverslag** in `docs/storingen/JJJJ-MM-DD-onderwerp.md`:

```text
Wat gebeurde er:     
Sinds / tot:         
Wie had er last van: 
Oorzaak:             
Oplossing:           
Gegevens geraakt?:   nee / ja → P14 doorlopen
Wat doen we om herhaling te voorkomen:
```
