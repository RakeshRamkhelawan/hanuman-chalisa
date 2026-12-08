# P05 — Code-review met een tweede AI-model

**Doel:** een onafhankelijke blik op de risicovolle delen, van een model van een andere maker dan Claude.
**Eigenaar en uitvoerder:** Loes · **Voorbereiding:** Claude · **Hoort bij:** ADR 0017

## Wanneer

- Vóór livegang (stap 10): volledige review.
- Na elke wijziging aan inloggen, rechten, verwijderen van gegevens of de AI-gids.

## Stappen

1. **Reviewpakket maken (Claude).** `python scripts/reviewpakket.py review/JJJJ-MM-DD-onderwerp.md` maakt één Markdown-bestand met (pas bij een kleinere review de lijst `BESTANDEN` in het script aan):
   - korte uitleg van de app en het onderwerp van de review;
   - de toegangsregels uit de blauwdruk;
   - de relevante code (alleen de gewijzigde of risicovolle bestanden);
   - de vaste reviewvragen hieronder.
   Het pakket bevat **geen geheimen en geen echte gebruikersgegevens**.
2. **Voorleggen (Loes).** Het pakket in Gemini of Mistral plakken of uploaden, met de opdracht: "Beoordeel deze code als ervaren beveiligingsreviewer. Beantwoord elke vraag. Geef per bevinding: bestand, regel, ernst (hoog/middel/laag), uitleg en voorstel."
3. **Antwoord teruggeven (Loes).** Het antwoord in het gesprek met Claude zetten.
4. **Beoordelen (Claude).** Per bevinding: terecht → oplossen (P01); niet terecht → uitleggen waarom. Loes beslist bij twijfel.
5. **Vastleggen.** Onderaan het reviewpakket: per bevinding het besluit (opgelost in commit … / bewust geaccepteerd omdat …). Het pakket gaat mee in de repository.

## Vaste reviewvragen

1. Kan een student op enige manier gegevens van een andere student zien of wijzigen?
2. Kan iemand zichzelf de leraarsrol geven of leraarsschermen openen?
3. Wordt alle invoer gecontroleerd, en wordt tekst van gebruikers en van de AI-gids veilig (als platte tekst) getoond?
4. Worden wachtwoorden, sessies en herstel-links veilig afgehandeld?
5. Staan er geheimen of persoonsgegevens in code, logbestanden of foutmeldingen?
6. Verdwijnen bij het verwijderen van een account echt alle gegevens van die student?
7. Kan de AI-gids misbruikt worden: limiet omzeilen, andere opdrachten laten uitvoeren, gegevens van anderen opvragen?
8. Wat zou je als eerste aanvallen, en hoe?

## Grens

Een AI-review is geen menselijke beveiligingsreview. Groeit de app sterk, of komen er betalingen bij, dan wordt een menselijke review opnieuw overwogen (nieuw ADR).
