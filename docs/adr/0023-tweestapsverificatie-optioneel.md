# 0023. Tweestapsverificatie als keuze voor iedereen

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes

## Context

ADR 0020 legt OWASP ASVS 5.0 niveau 2 vast als beveiligingsnorm. Het eerste voorstel was tweestapsverificatie verplicht voor het leraarsaccount en optioneel voor studenten. Loes kiest ervoor tweestapsverificatie voor iedereen als keuze aan te bieden, ook voor de leraar, zodat de drempel voor gebruik laag blijft.

## Besluit

Tweestapsverificatie (TOTP-app, met herstelcodes) is voor iedereen beschikbaar en voor niemand verplicht. Voor zover ASVS niveau 2 tweestapsverificatie verplicht stelt, is dit een bewuste afwijking. Compenserende maatregelen voor het leraarsaccount, dat de meeste toegang heeft:

- wachtwoord minimaal 16 tekens (SEC-AUT-09);
- e-mailmelding bij inloggen vanaf een nieuw apparaat of nieuwe browser (FR-ACC-11, SEC-AUT-10);
- strengere afremming bij foute pogingen (SEC-AUT-11);
- korte sessie: 30 minuten zonder activiteit, 8 uur maximaal (SEC-SES-04);
- extra wachtwoordbevestiging bij het openen van het beheerscherm (SEC-TOE-04);
- een herinnering bij elke keer inloggen zolang tweestapsverificatie uit staat (FR-ACC-09).

## Overwogen alternatieven

- Verplicht voor de leraar, optioneel voor studenten: sterkste bescherming van het account met de meeste toegang; door Loes niet gekozen.
- Verplicht voor iedereen: hoogste veiligheid, maar hogere drempel voor studenten.

## Gevolgen

Het leraarsaccount is zonder tweestapsverificatie kwetsbaar voor een gestolen of geraden wachtwoord; dan zijn alle gedeelde reflecties en het beheerscherm bereikbaar. De compenserende maatregelen verkleinen dat risico, maar heffen het niet op. Advies: Loes zet tweestapsverificatie voor haar eigen account aan. Bij een datalek via het leraarsaccount wordt dit besluit opnieuw bekeken.
