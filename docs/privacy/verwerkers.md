# Verwerkers en verwerkersovereenkomsten

Welke diensten persoonsgegevens verwerken voor hanumanchalisa.nl, waar, en of er een verwerkersovereenkomst is (AVG artikel 28). Volgens P14 A staat hier alleen de lijst met datum; de overeenkomsten zelf staan niet in de repository.

> Dit is geen juridisch advies. Concept door Claude (#53). Wat open staat, controleert Loes in het account van de dienst; zij vult de datum in.

**Laatst bijgewerkt:** 8 december 2026. Jaarlijks nalopen (P14 D): verwerkt de dienst nog in de EU, en zijn de voorwaarden veranderd?

| Verwerker | Waarvoor | Welke gegevens | Waar | Verwerkersovereenkomst | Nog na te gaan |
| --- | --- | --- | --- | --- | --- |
| OVH | Server (hosting) en back-upopslag | Alles in de database; back-ups versleuteld | EU: de server in een Europees datacenter, de back-ups in Frankfurt | Open: Loes zoekt in het OVH-account de verwerkersovereenkomst (onderdeel van de voorwaarden) en noteert de datum | Het datacenter van de server noteren |
| Brevo | E-mail versturen (ADR 0010) | E-mailadres, naam, een link; nooit de tekst van een reflectie, gesprek of feedback | EU (Frans bedrijf) | Open: Loes noteert de datum uit het Brevo-account | Of Brevo verzonden mails bewaart, en hoe lang |
| Mistral AI | AI-gids en de controle op inhoud (ADR 0016) | Vragen aan de gids, met de tekst van het vers; antwoorden | EU-endpoint (Frans bedrijf) | Open: Loes noteert de datum uit het Mistral-account | Dat gegevens van de API niet voor training worden gebruikt, en hoe lang Mistral ze bewaart |
| Better Stack | Bewaking: of de site en de taken werken (ADR 0032) | Geen persoonsgegevens van studenten: alleen het adres `/gezond` en een seintje per taak. Het account staat op naam van Loes | Nagaan | Waarschijnlijk niet nodig, omdat er geen persoonsgegevens van studenten doorheen gaan; Loes bevestigt | Waar de gegevens staan |

## Geen verwerker

- **Strato:** beheert de DNS van het domein en de mailbox info@. Daar gaan geen gegevens van de app doorheen. De mail die studenten zelf aan info@ sturen, valt onder verzoeken (P14 B).
- **GitHub:** bevat de code en documentatie, zonder gegevens van gebruikers (CLAUDE.md, harde grenzen).

## Als er een verwerker bijkomt

Eerst hier een regel, dan in het verwerkingsregister, dan in de privacyverklaring. Nagaan dat de dienst in de EU verwerkt; is dat niet zo, dan beslist Loes (ADR 0016: een Europese partij heeft de voorkeur).
