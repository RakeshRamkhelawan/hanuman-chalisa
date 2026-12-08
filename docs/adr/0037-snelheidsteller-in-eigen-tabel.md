# 0037. Snelheidsteller in een eigen tabel, met één databasevraag

- **Status:** Geaccepteerd (akkoord van Loes in PR #151, 8 december 2026)
- **Datum:** 2026-12-08
- **Besloten door:** Loes
- **Vervangt:** in ADR 0029 de regel "De tellers staan in de databasecache van Django"

## Context

Bij de verificatie voor livegang (#54) telde een test de databasevragen per pagina (NFR-PRF-06: hooguit 15). Elke pagina deed er 7 alleen voor de snelheidslimiet. Dat komt doordat de databasecache van Django een telling in losse stappen doet: kijken, toevoegen, ophalen, opnieuw wegschrijven, en telkens de cache tellen. Daardoor kwamen zes pagina's boven de 15. De telling was bovendien niet atomair: bij gelijktijdige verzoeken kon er een wegvallen (dat stond als shortcut in de code). En een verlopen teller met een IP-adres bleef in de cache staan tot die vol raakte.

## Besluit

- De tellers staan in een eigen tabel, `kern.Snelheidsteller`: één regel per IP-adres (of IPv6-blok), met de minuut en het aantal.
- Tellen is één databasevraag (`INSERT … ON CONFLICT … RETURNING`). Die is atomair, dus er valt geen telling meer weg.
- Bij de eerste telling van een nieuwe minuut verdwijnen de regels van eerdere minuten (`FOR UPDATE SKIP LOCKED`, zodat verzoeken nooit op elkaar wachten). Een IP-adres staat er zo hooguit een paar minuten.
- De rest van ADR 0029 blijft: 300 per minuut per IP-adres, het adres van Caddy, 429 met `Retry-After`.
- In dezelfde ronde: de sessie schrijft "laatst actief" hooguit eens per minuut weg, niet bij elk verzoek. De grens voor stilzitten (SEC-SES-03/04) wordt daardoor hooguit een minuut korter, nooit langer.

## Overwogen alternatieven

- **De databasecache houden en de eis lezen als "zonder de middleware":** dan blijft elke pagina 7 vragen duurder, en blijft de telling niet atomair.
- **Een cache in het geheugen van elk werkproces:** geen databasevragen, maar dan telt elk proces apart en ligt de echte grens hoger dan 300 (ADR 0029 koos juist voor één telling).

## Gevolgen

Elke pagina doet 6 databasevragen minder, en ingelogde pagina's meestal nog één minder. Er komt één kleine tabel bij (migratie `kern/0005`). De SQL is voor PostgreSQL geschreven; dat is de enige database van de app (ADR 0022). Het is vaste SQL met het IP-adres als parameter, zoals de gezondheidscheck (`kern/views.py`); dat blijft binnen SEC-INV-03 (geen zelfgebouwde SQL met invoer). De ORM kan deze atomaire telling niet in één vraag uitdrukken. Alleen Mijn gegevens zit nog boven de 15, omdat die pagina één vraag per soort gegevens doet. Dat is bewust en staat zo in de test.
