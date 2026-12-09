# P13 — Maandelijkse onderhoudsronde

**Doel:** de app en de server blijven veilig en actueel.
**Eigenaar:** Loes (akkoord) · **Uitvoerder:** Claude · **Hoort bij:** ADR 0014
**Wanneer:** eerste week van elke maand, op een moment dat Loes bereikbaar is.

## Termijnen voor lekken (ASVS V15.1.1, SEC-KET-05)

Een bekend lek in een onderdeel van de app (Python-bibliotheek, Docker-image, Debian-pakket in het image, Caddy, PostgreSQL) is binnen deze termijn gedicht: bijgewerkt, getest en uitgerold naar productie. De ernst komt uit de melding zelf (pip-audit, Debian, GitHub): de CVSS-score, of "actief misbruikt".

| Ernst | Termijn |
| --- | --- |
| Kritiek (CVSS 9 of hoger, of actief misbruikt) | 3 dagen |
| Hoog (CVSS 7 tot 9) | 14 dagen |
| Middel (CVSS 4 tot 7) | In de volgende maandelijkse ronde, uiterlijk 45 dagen |
| Laag | In een maandelijkse ronde, uiterlijk 90 dagen |

Raakt het lek een functie die de app niet gebruikt, dan mag de termijn een stap ruimer, met de reden in het verslag. Kan een update niet binnen de termijn (geen oplossing beschikbaar, of hij breekt iets), dan legt Claude een maatregel voor (functie uit, extra regel in de proxy of in Caddy) en noteert Loes het besluit in het verslag.

Waar lekken gezien worden: pip-audit bij elke `make check` en in deze ronde; `apt list --upgradable` in het draaiende image (hieronder); de Docker-images in deze ronde. Het server-OS zelf werkt bij met de automatische beveiligingsupdates (`docs/server.md`).

## Checklist

**Software**
- [ ] Tak `onderhoud/JJJJ-MM` gemaakt (P02)
- [ ] Python-bibliotheken bijgewerkt (beveiligingsupdates altijd, andere na afweging)
- [ ] Django op de laatste patchversie van de LTS-reeks
- [ ] Docker-images (Python, PostgreSQL, Caddy) bijgewerkt naar de laatste patchversie
- [ ] Geen openstaande Debian-beveiligingsupdates in het draaiende image (V15.2.1): `docker run --rm --user root --entrypoint sh hanumanchalisa-app:<omgeving> -c 'apt-get update -qq >/dev/null; apt list --upgradable'` geeft geen pakketten. Een losse container, want de dienst `app` komt niet op internet (ADR 0038). Wel: opnieuw bouwen en uitrollen, binnen de termijn hierboven
- [ ] `make check` groen, uitrollen naar test, korte controle door Loes, dan productie (P10)

**Server**
- [ ] Automatische beveiligingsupdates gelopen; herstart nodig? → in overleg met Loes
- [ ] Schijfruimte, geheugen, foutlogboek bekeken
- [ ] Alleen poorten 22, 80, 443 open
- [ ] fail2ban-blokkades en snelheidslimieten bekeken; ongewone pieken gemeld aan Loes
- [ ] OWASP ZAP-scan op de testomgeving; bevindingen van niveau middel of hoog via P01 oplossen (SEC-SRV-03)

**Back-ups**
- [ ] Back-ups van de afgelopen maand aanwezig, juiste grootte (P11)
- [ ] Elk kwartaal (jan, apr, jul, okt): hersteltest (P11)

**Privacy**
- [ ] Inactieve accounts: waarschuwingen verstuurd en verlopen accounts verwijderd (automatisch; controleren dat het gelopen is)
- [ ] Open verzoeken van studenten afgehandeld (P14)

**AI-gids**
- [ ] Kosten van de afgelopen maand vs. budget (P16)
- [ ] Signaleringen en schorsingen van de afgelopen maand (alleen soorten en aantallen); limieten zo nodig bijstellen
- [ ] Steekproef: 5 willekeurige, geanonimiseerde vragen en antwoorden beoordeeld op juistheid — alleen als studenten daar in de privacyverklaring over zijn geïnformeerd; anders overslaan

**Feedback**
- [ ] Binnengekomen feedback van studenten doorgenomen; acties naar P15 (inhoud) of P01 (functie)

## Verslag

Kort verslag aan Loes: wat bijgewerkt, eventuele bevindingen, besluiten nodig. Na akkoord samenvoegen (P02).
