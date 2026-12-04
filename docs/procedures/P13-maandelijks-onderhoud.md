# P13 — Maandelijkse onderhoudsronde

**Doel:** de app en de server blijven veilig en actueel.
**Eigenaar:** Loes (akkoord) · **Uitvoerder:** Claude · **Hoort bij:** ADR 0014
**Wanneer:** eerste week van elke maand, op een moment dat Loes bereikbaar is.

## Checklist

**Software**
- [ ] Tak `onderhoud/JJJJ-MM` gemaakt (P02)
- [ ] Python-bibliotheken bijgewerkt (beveiligingsupdates altijd, andere na afweging)
- [ ] Django op de laatste patchversie van de LTS-reeks
- [ ] Docker-images (Python, PostgreSQL, Caddy) bijgewerkt naar de laatste patchversie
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
