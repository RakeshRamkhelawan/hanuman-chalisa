# P10 — Uitrollen en terugdraaien

**Doel:** een nieuwe versie komt veilig live, en een fout is binnen minuten terug te draaien zonder gegevensverlies.
**Eigenaar:** Loes (startsein) · **Uitvoerder:** Claude · **Hoort bij:** ADR 0013, 0026

## A. Naar de testomgeving

1. `make check` groen (P03).
2. Op de server in `/srv/hanumanchalisa/test`: de tak ophalen, containers opnieuw bouwen, databasewijzigingen doorvoeren (`migrate`), statische bestanden verzamelen.
3. Gezondheidscheck: de pagina `/gezond` geeft "ok" en inloggen met een testaccount werkt.
4. Melden aan Loes: wat er staat en welke scenario's ze kan testen (P04).

## B. Naar productie

Alleen na **uitdrukkelijk startsein van Loes**, en alleen een versie die eerst op test heeft gestaan en is goedgekeurd.

1. Controleren dat `main` precies de goedgekeurde versie is; Git-tag zetten (`v1.2.0`, P02).
2. **Back-up van de productiedatabase** maken en controleren dat het bestand er is en niet leeg is (P11).
3. Versie ophalen in `/srv/hanumanchalisa/prod`, containers bouwen.
4. Databasewijzigingen doorvoeren.
5. Kennisbank bijwerken: `manage.py importeer_kennis` (alleen gewijzigde documenten, P18).
6. Containers herstarten.
7. Gezondheidscheck: `/gezond`, inloggen met het leraarsaccount, één vers openen, de AI-gids één vraag stellen.
8. Melden aan Loes: versie, tijdstip, uitkomst gezondheidscheck. `CHANGELOG.md` bijgewerkt.

## C. Terugdraaien

**Wanneer:** de gezondheidscheck faalt, of Loes meldt een ernstige fout na uitrollen.

1. Loes informeren dat er teruggedraaid wordt.
2. Vorige tag ophalen en containers opnieuw starten.
3. Hebben de databasewijzigingen het terugdraaien onmogelijk gemaakt: de back-up uit stap B2 terugzetten (P11). **Let op:** wat studenten tussen het uitrollen en nu hebben gedaan, gaat dan verloren — dit alleen na akkoord van Loes.
4. Gezondheidscheck opnieuw.
5. Oorzaak vastleggen (P12, storingsverslag) en via P01 herstellen.

## D. Onderhoudsmodus (NFR-BES-05)

Elke pagina toont dan "We zijn even bezig" (status 503); `/gezond` blijft werken, dus de bewaking gaat niet af.

- **Aan:** `sudo sh -c "cd /srv/hanumanchalisa/<omgeving> && ONDERHOUDSMODUS=1 docker compose up -d app"`.
- **Uit:** dezelfde opdracht zonder `ONDERHOUDSMODUS=1`.
- Moet de modus een herstart van de server overleven, zet dan `ONDERHOUDSMODUS=1` in `.env` (Loes, P08).

## Regels

- Databasewijzigingen zo maken dat de vorige versie er nog mee kan werken waar mogelijk (eerst toevoegen, pas in een latere versie verwijderen).
- Niet uitrollen naar productie op een moment dat Loes de komende twee uur niet bereikbaar is.
- Nooit direct op de productieserver code aanpassen.
