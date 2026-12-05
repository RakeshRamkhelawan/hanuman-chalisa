# P09 — Domein (Strato) en e-mail (Brevo) inrichten

**Doel:** hanumanchalisa.nl wijst naar de server en mails van de app komen aan, niet in de spam.
**Eigenaar en uitvoerder:** Loes, samen met Claude (stap voor stap) · **Hoort bij:** ADR 0010

## Vooraf

- IP-adres(sen) van de OVH-server (IPv4, eventueel IPv6) — uit P07.
- Inloggen bij Strato en Brevo (tweestapsverificatie aan, P08).
- Nagaan of de mailbox info@hanumanchalisa.nl bestaat (Strato e-mailpakket). Zo niet: aanmaken, of een doorsturing naar een bestaand adres van Loes.

## Stap A — Webadressen (Strato DNS)

| Type | Naam | Waarde |
| --- | --- | --- |
| A | `@` (hanumanchalisa.nl) | IPv4 van de server |
| A | `www` | IPv4 van de server |
| A | `test` | IPv4 van de server |
| AAAA | idem, als de server IPv6 heeft | IPv6 van de server |

Controle: na verwerking (kan tot enkele uren duren) geven `hanumanchalisa.nl`, `www` en `test` het juiste adres; Caddy haalt daarna zelf de certificaten op.

## Stap B — E-mail via Brevo

1. In Brevo het domein hanumanchalisa.nl toevoegen en afzender `info@hanumanchalisa.nl` aanmaken.
2. Brevo toont de exacte DNS-records. Die precies zo overnemen in Strato:
   - **SPF** (TXT op `@`): één SPF-record, waarin zowel Strato-mail (als info@ daar staat) als Brevo voorkomen. Nooit twee SPF-records.
   - **DKIM** (de record(s) die Brevo opgeeft).
   - **Brevo-verificatiecode** (TXT).
   - **DMARC** (TXT op `_dmarc`): beginnen met `p=none` en een rapportadres; na een maand zonder problemen naar `p=quarantine`.
3. In Brevo op "verifiëren" klikken tot alles groen is.
4. Testmail vanuit de testomgeving naar een eigen adres; in de ontvangen mail controleren dat SPF, DKIM en DMARC "pass" zijn.
5. In Brevo bij Transactional → Settings "Anonymous email tracking" op Yes: tracking helemaal uitzetten kan daar niet (zie `docs/server.md`, E-mail).

Uitgevoerd op 5 december 2026 (#19); wat er staat, staat in `docs/server.md`, sectie E-mail.

## Vastleggen

In `docs/server.md`: welke records er staan en wanneer ingesteld (zonder inloggegevens).

## Wijzigen later

Elke DNS-wijziging opnieuw samen, met eerst een schermafbeelding van de huidige records als terugvalpunt.
