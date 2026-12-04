# 0010. E-mail via Brevo, afzender info@hanumanchalisa.nl

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes (met Rakesh)

## Context

De app verstuurt bevestigingsmails, wachtwoordherstel, meldingen van feedback en een direct bericht aan Loes bij elke gedeelde reflectie.

## Besluit

Brevo (bestaand gratis account), afzender info@hanumanchalisa.nl. Domein verifiëren met SPF, DKIM en DMARC in de DNS bij Strato; Loes en Claude doen dat samen. Eerst nagaan of de mailbox info@ bestaat.

## Overwogen alternatieven

- Mail via de eigen server: grote kans op spam-map.
- Andere dienst (Postmark, Mailgun): kan, maar Brevo is al beschikbaar.

## Gevolgen

Betrouwbare bezorging zonder kosten bij dit volume. Brevo is verwerker: verwerkersovereenkomst nodig. Let op de dagelijkse limiet van het gratis account bij groei.
