# E3 — Niet-functionele eisen

Hoe goed de app moet werken. Uitgangspunt: tot 100 studenten in het eerste jaar.

## PRF — Prestaties en capaciteit

| Nr | Eis | Toetsbaar als |
| --- | --- | --- |
| NFR-PRF-01 | Pagina's (zonder AI-gids) laden binnen 500 ms op de server bij 95% van de verzoeken | Meting op test met 20 gelijktijdige gebruikers |
| NFR-PRF-02 | Volledige pagina zichtbaar binnen 2 s op een gemiddelde 4G-verbinding | Lighthouse-meting op mobiel: prestatie ≥ 90 |
| NFR-PRF-03 | Antwoord van de AI-gids binnen 15 s bij 95% van de vragen; wachtindicator zichtbaar | Meting op test |
| NFR-PRF-04 | Capaciteit: 100 geregistreerde studenten, 20 tegelijk actief, zonder merkbare vertraging | Belastingtest op test |
| NFR-PRF-05 | Paginagewicht max. 500 kB bij eerste bezoek (lettertypen inbegrepen), daarna uit cache | Meting |
| NFR-PRF-06 | Geen databasevragen in lussen (N+1); max. 15 databasevragen per pagina | Test met vraagteller |

## BES — Beschikbaarheid en herstel

| Nr | Eis | Toetsbaar als |
| --- | --- | --- |
| NFR-BES-01 | Beschikbaarheid 99% per maand (max. ca. 7 uur uitval), gepland onderhoud niet meegeteld | Uptime-dienst |
| NFR-BES-02 | Maximaal gegevensverlies bij een ramp: 24 uur (dagelijkse back-up) | P11 |
| NFR-BES-03 | Hersteltijd na een ramp: binnen 4 uur weer online | Hersteltest P11 |
| NFR-BES-04 | Uitval van Mistral of Brevo legt de rest van de app niet stil | FR-GDS-09, FR-MAIL-04 |
| NFR-BES-05 | Onderhoudsmodus met nette melding | Te schakelen zonder code te wijzigen |

## GBR — Gebruik en apparaten

| Nr | Eis | Toetsbaar als |
| --- | --- | --- |
| NFR-GBR-01 | Werkt in de laatste twee versies van Chrome, Edge, Firefox en Safari (computer) en Safari (iOS) en Chrome (Android) | Handmatige test vóór livegang |
| NFR-GBR-02 | Ontworpen voor de telefoon eerst; bruikbaar vanaf 320 px breed | Test op smal scherm |
| NFR-GBR-03 | Toegankelijk volgens WCAG 2.1 AA (P17, ADR 0015) | P17 volledig afgevinkt |
| NFR-GBR-04 | Teksten in begrijpelijk Nederlands (taalniveau B1 voor uitleg en meldingen; de leerinhoud mag dieper) | Controle door Loes |
| NFR-GBR-05 | Toon van de leerinhoud: mystieke diepgang in natuurlijke, toegankelijke taal | Controle door Loes |
| NFR-GBR-06 | Basisfuncties werken zonder JavaScript | Test met JavaScript uit |

## ONH — Onderhoudbaarheid

| Nr | Eis | Toetsbaar als |
| --- | --- | --- |
| NFR-ONH-01 | Codekwaliteit volgens E5 | `make check` groen |
| NFR-ONH-02 | Opbouw volgens E2 (apps, lagen) | Review P05 |
| NFR-ONH-03 | Testdekking ≥ 80%, rechtenlogica 100% | `make check` |
| NFR-ONH-04 | Zo weinig mogelijk externe bibliotheken; elke nieuwe bibliotheek met reden in het stapverslag | Review |
| NFR-ONH-05 | Alle bibliotheken met een open-source licentie die gebruik in deze app toestaat | Licentiecontrole in `make check` |
| NFR-ONH-06 | De hele omgeving is met één commando op te bouwen (Docker Compose) | Nieuwe testomgeving vanaf nul in < 30 min |

## PRV — Privacy (aanvullend op ADR 0008 en P14)

| Nr | Eis | Toetsbaar als |
| --- | --- | --- |
| NFR-PRV-01 | Alle gegevens en back-ups binnen de EU | Verwerkerslijst P14 |
| NFR-PRV-02 | Geen persoonsgegevens in logbestanden (alleen intern kenmerk); geen inhoud van reflecties of gesprekken in logs | Test op logregels |
| NFR-PRV-03 | Geen tracking, geen externe scripts, lettertypen of bronnen van derden in de browser | CSP (E4) staat alleen eigen domein toe |
| NFR-PRV-04 | Alleen een sessiecookie en een CSRF-cookie; geen cookiebanner nodig | Controle in browser |
| NFR-PRV-05 | Gegevens verwijderen is binnen 1 minuut definitief (behalve back-ups, max. 30 dagen) | FR-PRV-02 |

## KOS — Kosten

| Nr | Eis | Toetsbaar als |
| --- | --- | --- |
| NFR-KOS-01 | Draait op de bestaande OVH-server naast Kindstem, zonder extra server | P07 |
| NFR-KOS-02 | AI-gids max. € 10 per maand inclusief embeddings (harde limiet, instelbaar) | Mistral-instelling P16 |
| NFR-KOS-03 | Geen betaalde ontwikkeldiensten (geen GitHub Actions) | ADR 0011 |
