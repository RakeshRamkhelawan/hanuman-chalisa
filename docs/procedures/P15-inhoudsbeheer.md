# P15 — Inhoudsbeheer

**Doel:** de leerinhoud blijft juist, eerbiedig en verbetert doorlopend, zonder dat voortgang van studenten verloren gaat.
**Eigenaar:** Loes · **Ondersteuning:** Claude · **Hoort bij:** ADR 0009

## Bronnen en wat leidend is

- **Vóór de eerste import (stap 5):** de skill in `skill/` is leidend.
- **Na de eerste import:** de database is leidend; Loes past teksten aan via het beheerscherm.
- **Elke maand** (P13) exporteert Claude de inhoud uit de database terug naar `skill/` met `manage.py exporteer_inhoud` (`docs/server.md`), zodat skill en app gelijk blijven. Alleen wat Loes heeft aangepast, verandert in de bestanden.

## Een tekst verbeteren

1. Loes past de tekst aan in het beheerscherm (vers, laag of oefenvraag), of vraagt Claude om een voorstel.
2. Bij inhoudelijke wijziging (vertaling, uitleg, commentaar): bron noemen of controleren in `skill/references/bronnen.md`.
3. Voortgang van studenten blijft staan; een gewijzigde laag wordt niet opnieuw als "ongelezen" gemarkeerd, tenzij Loes dat wil.
4. Wijziging komt mee in de maandelijkse export naar de skill.

## Kennis voor de gids

Aanvullende documenten voor de AI-gids (commentaren, essays, eigen lesteksten) gaan via P18 in de map `kennis/`, niet via het beheerscherm.

## Kwaliteitsregels voor inhoud

- Toon: mystieke diepgang in natuurlijke, toegankelijke taal.
- Devanagari en transliteratie alleen wijzigen na controle tegen een betrouwbare editie; varianten benoemen, niet stilzwijgend kiezen.
- Commentaren van anderen altijd in eigen woorden, met naam van de commentator; nooit lange stukken overnemen (auteursrecht).
- Beloften uit de tekst (bescherming, genezing) weergeven als traditie, niet als garantie.
- Beeld: geen prenten of afbeeldingen waarvan de rechten onbekend zijn; eigen ornamenten of werk van vóór 1929.

## Feedback van studenten

1. Feedback komt binnen via de knop "Geef feedback" (per vers of algemeen) en verschijnt in het leraarsoverzicht.
2. Loes beoordeelt elke maand (P13): **inhoud** → deze procedure · **functie of fout** → P01 · **niets doen** → kort noteren waarom.
3. Optioneel: de student een kort antwoord sturen dat de feedback is verwerkt.

## Grote inhoudelijke wijziging

Een nieuwe laag, een nieuw station of een andere opbouw van het pad is een functie-wijziging: via P06 (besluit) en P01 (bouwen).
