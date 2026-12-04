# P04 — Testen

**Doel:** elke functie werkt aantoonbaar, voor de student én de leraar, zonder dat echte gegevens gebruikt worden.
**Eigenaar:** Loes · **Uitvoerders:** Claude (automatisch), Loes (handmatig) · **Hoort bij:** ADR 0007

## Soorten tests

| Soort | Wat | Wie | Wanneer |
| --- | --- | --- | --- |
| Onderdeeltests | Eén functie, bijv. voortgang opslaan | Claude | Bij elke wijziging |
| Routetests | Complete weg, bijv. aanmelden → bevestigen → vers lezen → reflectie delen → feedback zien | Claude | Bij elke wijziging |
| Toegangstests | Elke regel uit de blauwdruk (onderdeel Toegangsregels) | Claude | Bij elke wijziging; nooit verwijderen |
| Handmatige scenario's | Echt gebruik op de testomgeving | Loes | Per bouwstap |
| Toegankelijkheid | P17 | Claude + Loes | Per scherm, en vóór livegang |
| AI-gids evaluatie | 20 vaste vragen (P16) | Loes | Stap 8 en na wijziging aan de gids |
| Aanvalsscan | OWASP ZAP (P03) | Claude | Vóór livegang, na grote wijzigingen |

## Testdata

- **Nooit echte gebruikersgegevens** buiten de productieserver, ook niet om een fout na te bootsen.
- Op de testomgeving alleen verzonnen accounts:
  - `student.test1@hanumanchalisa.nl` en `student.test2@…` (twee studenten, om toegang tussen studenten te testen)
  - `leraar.test@hanumanchalisa.nl`
- Testwachtwoorden staan in de wachtwoordkluis (P08), niet in documenten.
- Testmails gaan naar een opvangadres, niet naar echte personen.

## Sjabloon: handmatig scenario

```text
Nr:         [S-stap-volgnummer, bijv. S04-03]
Eisen:      [eisnummers, bijv. FR-ACC-03]
Als:        [student / leraar], ingelogd als [testaccount]
Doe:        [stappen, genummerd]
Verwacht:   [wat je moet zien]
Uitkomst:   goed / fout — [wat er gebeurde, eventueel schermafbeelding]
```

Claude levert per issue de scenario's mee in het stapverslag van de pull request; Loes vult de uitkomst in en geeft die terug in het gesprek of in de pull request. Aan het eind van een bouwstap volgen de acceptatiecriteria uit de blauwdruk in samenhang (P01).

## Gevonden fout

1. Loes beschrijft wat ze deed, wat ze verwachtte en wat er gebeurde.
2. Claude maakt eerst een test die de fout laat zien, dan de oplossing; de test blijft bestaan.
3. Opnieuw P01 vanaf stap 4.
