# 0039. Geheimen in `.env` met rechten 600, met een kopie in Bitwarden, zonder kluisdienst

- **Status:** Voorgesteld (definitief met de PR van #154)
- **Datum:** 2026-12-09
- **Besloten door:** Loes

## Context

ASVS V13.3.1 vraagt dat een app haar geheimen uit een kluisdienst haalt, zoals HashiCorp Vault of een sleutelbeheer van een cloud. Zo'n dienst geeft sleutels per aanvraag uit, logt wie wat opvraagt en kan ze automatisch vervangen.

In deze app staan de geheimen in `.env` naast `compose.yml` op de server: rechten 600, eigenaar `hanuman` (P08). Docker Compose geeft elke dienst alleen de variabelen die hij nodig heeft (ADR 0038). Loes bewaart een kopie in Bitwarden (`vault.bitwarden.eu`, map "hanumanchalisa"), met tweestapsverificatie. De geheime sleutel van de back-ups staat daarnaast offline.

## Besluit

Geen kluisdienst. `.env` met rechten 600 blijft de plek waar de app haar geheimen leest; Bitwarden is de kopie en de bron bij vervangen. Dit is een bewuste afwijking van V13.3.1.

Wat de afwijking klein houdt:

- Het bestand is alleen leesbaar voor `hanuman` en root. Containers krijgen alleen de eigen variabelen (ADR 0038), dus de app kent het wachtwoord van de database-superuser niet.
- Test en productie hebben elk een eigen `.env` met eigen geheimen (P08).
- Geheimen komen nooit in de repository, in de chat of in logs (P08, SEC-EXT-02, gitleaks bij elke commit).
- Vervangen gaat volgens P08: jaarlijks, en direct bij een vermoeden van uitlekken.
- De back-ups bevatten geen `.env`. De geheime sleutel van age staat niet op de server.

## Overwogen alternatieven

- **Een kluisdienst op de server (bijv. Vault of OpenBao):** nog een dienst om bij te werken, te bewaken en te back-uppen, met een eigen ontgrendelsleutel die toch ergens op de server moet staan. Wie root heeft, leest de geheimen dan ook. Veel beheer voor één kleine app.
- **Sleutelbeheer bij een cloud (bijv. OVH KMS):** de app hangt dan bij elke start af van een externe dienst, en de toegangssleutel daarvoor staat weer in `.env`.
- **Docker secrets (bestanden in `/run/secrets`):** werkt in Compose zonder Swarm alleen als gekoppeld bestand. Dat is dezelfde bescherming als `.env`, met meer bestanden om te beheren.

## Gevolgen

- Wie root of `sudo` heeft op de server, kan de geheimen lezen. Dat is zo bij elke oplossing op deze ene server; daarom blijft SSH alleen met sleutels en is root-login uit (P07).
- In de ASVS-checklist staat V13.3.1 op "bewust afwijkend" met verwijzing naar dit ADR.
- Groeit de app (meer servers, meer beheerders), dan is een kluisdienst opnieuw het overwegen waard.
