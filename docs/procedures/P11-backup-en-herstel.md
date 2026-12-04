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

- Back-ups worden **versleuteld** vóór ze de server verlaten (sleutel in de kluis + offline kopie).
- De opslag heeft **versiebeheer en verwijderbeveiliging**: back-ups zijn gedurende de bewaartermijn niet te wissen of te overschrijven, ook niet vanaf de server. De server heeft alleen rechten om toe te voegen (SEC-DAT-05).
- Opslag: **OVH Object Storage (S3), in een andere regio dan de server** (besluit #3, Loes, 4 december 2026). De bucket krijgt versiebeheer en Object Lock in de modus "compliance", met 30 dagen bewaartermijn. De toegangssleutel van de server mag alleen toevoegen. Loes maakt de opslag aan volgens een stappenplan van Claude; de sleutel gaat in de kluis (#2).
  - Bucket `hanumanchalisa-backups`, regio Frankfurt (`de`), endpoint `https://s3.de.io.cloud.ovh.net/`.
  - S3-gebruiker `backup` voor de server, met een beleid dat alleen `s3:PutObject` op deze bucket toestaat. De sleutels staan alleen in de kluis en in `.env` op de server.
- Een kopie van de laatste dump blijft ook op de server in `/srv/hanumanchalisa/backups` (7 dagen).
- De testomgeving wordt niet geback-upt.

## Controle

- Dagelijks: het back-upscript meldt een fout per e-mail aan Loes als de back-up mislukt of verdacht klein is.
- Maandelijks (P13): controleren dat de back-ups er zijn en de juiste grootte hebben.

## Hersteltest (elk kwartaal)

1. Nieuwste back-up ophalen en ontsleutelen.
2. Terugzetten in een **tijdelijke, afgeschermde** database (niet productie, niet test).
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

Een verwijderd account staat nog maximaal 30 dagen in back-ups. Dit staat in de privacyverklaring. Na terugzetten van een back-up worden accounts die intussen verwijderd waren, opnieuw verwijderd (lijst van verwijderingen bijhouden, zonder inhoud).
