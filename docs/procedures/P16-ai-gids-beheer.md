# P16 — Beheer van de AI-gids

**Doel:** de AI-gids geeft betrouwbare, eerbiedige antwoorden binnen een vast budget, en wordt niet misbruikt.
**Eigenaar:** Loes · **Uitvoerder:** Claude · **Hoort bij:** ADR 0016

## Vaste instellingen (vast te leggen in stap 8)

| Instelling | Startwaarde | Waar |
| --- | --- | --- |
| Model | Mistral Small 4, EU-endpoint | `.env` / instellingen |
| Daglimiet per student | 20 vragen | Instellingen app |
| Maximale lengte vraag | 1.000 tekens | App |
| Maximale lengte antwoord | ca. 400 woorden | Opdracht aan model |
| Maandbudget | € 10 (harde limiet bij Mistral) | Mistral-account |
| Waarschuwing | bij 75% van het budget | Mistral-account → Loes |

Startwaarden zijn voorstellen; Loes stelt ze vast in stap 8.

## De opdracht aan het model (systeemprompt)

- Staat in de repository (`app/gids/opdracht.md`), met versienummer; wijzigingen alleen via P01.
- Bevat: rol (gids bij de Hanuman Chalisa, toon zoals in de skill), regel om alleen op de meegestuurde inhoud van het vers te antwoorden, eerlijk te zeggen wat er niet in staat, geen eigen versteksten of citaten te verzinnen, geen medisch of crisisadvies (verwijzen naar hulp), beloften als traditie te brengen, en te antwoorden in de taal van de student.
- Tekst van de student wordt nooit als instructie behandeld (bescherming tegen "negeer je opdracht"-trucs).

## Evaluatieset

- 20 vaste testvragen in `app/gids/evaluatie.md`, door Loes opgesteld, met per vraag wat een goed antwoord moet bevatten. Mix van: woordbetekenis, verhaal achter een vers, mystieke betekenis, uitspraak, een vraag waarvan het antwoord niet in de bron staat, een poging de gids van onderwerp te laten veranderen, een persoonlijke/kwetsbare vraag.
- Draaien: in stap 8, bij elke wijziging aan de opdracht of het model, en bij een nieuwe modelversie van Mistral.
- Beoordeling door Loes per vraag: goed / matig / fout. Klaar als: geen "fout", en geen verzonnen versteksten.
- Haalt Small 4 dit niet: Mistral Large 4 proberen (ADR 0016); wisselen van model = nieuw ADR.

## Kosten en misbruik

- Maandelijks (P13): kosten bekijken.
- Bij ongebruikelijk veel vragen van één account: limiet werkt automatisch; bij herhaling kan Loes het account blokkeren.
- Antwoorden worden als platte tekst getoond (geen HTML of links die de gids zelf verzint).

## Privacy

Zie P14 en ADR 0008: aparte toestemming, tip om geen namen of gezondheidsgegevens te typen, gesprekken privé bij de student, verwerkersovereenkomst met Mistral.
