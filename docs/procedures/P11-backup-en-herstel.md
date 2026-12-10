# P11 — Back-up en herstel

**Doel:** voortgang, reflecties en gesprekken van studenten gaan nooit verloren.
**Eigenaar:** Loes · **Uitvoerder:** Claude · **Hoort bij:** ADR 0013

## Wat, wanneer, waar

| Wat | Wanneer | Bewaard |
| --- | --- | --- |
| Productiedatabase (volledige dump) | Dagelijks 03:30, automatisch | 30 dagen |
| Productiedatabase | Vóór elke uitrol naar productie (P10) | 30 dagen |
| `.env` en Caddy-config | Bij elke wijziging | In de kluis (P08), niet in de back-up-opslag |
| Code | Altijd | GitHub (P02) |

- Back-ups worden **versleuteld** met age vóór ze op schijf komen (ADR 0031). De openbare sleutel staat in `compose.yml`; de geheime sleutel alleen in de kluis + offline kopie. Wie die kwijtraakt, kan geen enkele back-up meer lezen.
- Script `app/backup.py`, als dienst `backup` in `compose.yml`, gestart door de timer `hanuman-backup@<omgeving>.timer` op de server (03:30).
- De opslag heeft **versiebeheer en verwijderbeveiliging**: back-ups zijn gedurende de bewaartermijn niet te wissen of te overschrijven, ook niet vanaf de server. De server heeft alleen rechten om toe te voegen (SEC-DAT-05).
- Opslag: **OVH Object Storage (S3), in een andere regio dan de server** (besluit #3, Loes, 4 december 2026). De bucket krijgt versiebeheer en Object Lock in de modus "compliance", met 30 dagen bewaartermijn. De toegangssleutel van de server mag alleen toevoegen. Loes maakt de opslag aan volgens een stappenplan van Claude; de sleutel gaat in de kluis (#2).
  - Bucket `hanumanchalisa-backups`, regio Frankfurt (`de`), endpoint `https://s3.de.io.cloud.ovh.net/`.
  - Per omgeving een eigen S3-gebruiker (`backup` voor test, `backup-prod` voor productie, sinds #56) voor de server, met een beleid dat alleen `s3:PutObject` op deze bucket toestaat. De sleutels staan alleen in de kluis en in `.env` op de server.
- Een kopie van de laatste dump blijft ook op de server in `/srv/hanumanchalisa/backups` (7 dagen).
- Tot de livegang wordt de testomgeving geback-upt (alleen testgegevens), zodat de keten al echt werkt (ADR 0031). Daarna alleen productie.

## Controle

- Dagelijks: het back-upscript meldt zich bij een heartbeat in Better Stack; bij een fout, een verdacht kleine dump of als de melding uitblijft, mailt Better Stack Loes (ADR 0031).
- Maandelijks (P13): controleren dat de back-ups er zijn en de juiste grootte hebben.

## Hersteltest (elk kwartaal)

Loes start op de server `sudo bash /srv/hanumanchalisa/<omgeving>/deploy/hersteltest.sh <omgeving>` en geeft de geheime sleutel als daarom wordt gevraagd. Het script doet stap 1 tot en met 4.

1. Nieuwste back-up ophalen en ontsleutelen.
2. Terugzetten in een **tijdelijke, afgeschermde** database (niet productie, niet test; zonder netwerk).
3. Controleren: aantal gebruikers, voortgang en reflecties kloppen met productie op dat moment.
4. Tijdelijke database verwijderen.
5. Uitkomst vastleggen in `docs/hersteltests.md` (datum, duur, uitkomst).

## Herstel in een noodgeval

Alleen na akkoord van Loes, omdat gegevens na het back-upmoment verloren gaan:

1. Site in onderhoudsmodus.
2. Juiste back-up kiezen (meestal de laatste goede).
3. Terugzetten in productie.
4. Gezondheidscheck (P10).
5. Onderhoudsmodus uit; storingsverslag (P12). Bij verlies van gegevens van studenten: beoordelen of dit een datalek is (P14).

## Verwijderde accounts

Een verwijderd account staat nog maximaal 30 dagen in back-ups. Dit staat in de privacyverklaring. Na terugzetten van een back-up worden accounts die intussen verwijderd waren, opnieuw verwijderd (lijst van verwijderingen bijhouden, zonder inhoud). De lijst is `privacy.Verwijderd` (alleen kenmerk en datum, FR-PRV-05); na het terugzetten draait de beheerder `docker compose exec -T app python manage.py verwijder_opnieuw`, als stap tussen terugzetten en de gezondheidscheck.
