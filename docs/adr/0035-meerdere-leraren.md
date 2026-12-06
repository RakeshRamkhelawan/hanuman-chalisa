# 0035. Meerdere leraren: elke student heeft één leraar, Loes is beheerder

- **Status:** Geaccepteerd
- **Datum:** 2026-12-06
- **Besloten door:** Loes
- **Vervangt:** het deel "twee rollen" van ADR 0006

## Context

ADR 0006 ging uit van één leraar: Loes, tevens beheerder. Meerdere leraren stonden op de lijst voor later. Loes wil nu meer leraren kunnen toevoegen. De leraarsomgeving (stap 9) is nog niet gebouwd, dus dit is het goedkoopste moment om het te regelen.

Bij meerdere leraren telt vooral wie wat mag zien. Een student deelt een reflectie "met de leraar" en bedoelt daarmee één persoon. Reflecties kunnen iets zeggen over iemands geloof (AVG).

## Besluit

**Drie rollen:**
- **student**
- **leraar:** begeleidt de eigen studenten.
- **beheerder:** dit is Loes. Een beheerder heeft alles wat een leraar heeft, en daarbij:
  - alle studenten;
  - het koppelen en verplaatsen van studenten;
  - het beheerscherm;
  - de inhoud;
  - de kennisbank;
  - het beveiligingslog.

Rollen worden alleen op de server toegekend, met `manage.py zet_rol` (FR-ACC-10 blijft).

**Eén leraar per student.** Elke student heeft één begeleider. Een nieuwe student, of een student zonder begeleider, valt onder de beheerder. Alleen de beheerder koppelt een student aan een begeleider of verplaatst een student naar een ander, en dat gebeurt in de app. Elke koppeling of verplaatsing komt in het beveiligingslog. De student ziet op het eigen account wie de begeleider is.

**Alles hoort bij de student, niet bij de leraar.** Bij verplaatsen gaan de volgende gegevens mee naar de nieuwe begeleider:
- gedeelde reflecties;
- reacties;
- opdrachten;
- oefenresultaten;
- notities.

De vorige leraar ziet daarna niets meer van die student. Zo gaat ook de overdracht als een leraar stopt.

**Wie wat ziet:**

| | Eigen leraar | Andere leraar | Beheerder |
| --- | --- | --- | --- |
| Overzicht en detail van de student | ja | nee (404) | ja |
| Gedeelde reflecties | ja | nee (404) | ja |
| Niet-gedeelde reflecties en gidsgesprekken | nee | nee | nee |
| Notities bij de student (met de naam van wie ze schreef) | ja, ook die van eerdere leraren | nee | ja |
| Feedback van de student | ja | nee | ja, alle feedback |
| Blokkeren en deblokkeren | ja | nee | ja, iedereen |

"Een andere leraar ziet de notities" betekent hier: een volgende leraar van dezelfde student ziet wat eerdere leraren schreven. Een leraar zonder die student ziet de student helemaal niet, en dus ook de notities niet.

**Mails** (de inhoud blijft altijd buiten de mail, FR-MAIL-03):

| Mail | Gaat naar |
| --- | --- |
| Gedeelde reflectie | de eigen begeleider |
| Nieuwe feedback | de eigen begeleider en de beheerder |
| Signalering van de gids | de eigen begeleider en de beheerder |

Heeft een student geen eigen leraar, dan gaat de mail alleen naar de beheerder.

**Tweestapsverificatie:** verplicht voor een leraar. Zolang die uit staat, ziet een leraar geen studentgegevens. Voor de beheerder blijft het een keuze (ADR 0023), met de compenserende maatregelen van ADR 0023.

## Overwogen alternatieven

- **Groepen met meerdere leraren per groep:** meer schermen en meer regels. Eén leraar per student volstaat voor wat Loes nu wil.
- **Gegevens blijven bij de oude leraar na verplaatsen:** de nieuwe leraar begint dan blind en de oude houdt toegang die niet meer nodig is.
- **De rol toekennen in de app:** een formulier dat de rol kan wijzigen, vergroot het risico op misbruik. Een rol toekennen gebeurt zelden. Het commando op de server volstaat en komt in het log.

## Gevolgen

- **E1 en E7:** de rollen, de LER-eisen en de mails worden aangepast. `Gebruiker` krijgt de rol beheerder en een veld `begeleider`. `begeleiding.Notitie` krijgt een `schrijver`.
- **Stap 9 bouwt dit in** (#48, #49, #50).
- **Wat bij stap 9 verandert aan bestaande code:**
  - `meldingen.mail.aan_leraar` mailt nu nog elke leraar. Dat wordt "de begeleider, eventueel samen met de beheerder".
  - Het beheerscherm wordt alleen voor de beheerder.
  - `kern.rechten.leraar` wordt "leraar of beheerder"; daarbij komt een controle "is dit mijn student".
- **Loes zelf:** zij zet haar eigen account bij stap 9 eenmalig om naar beheerder, met `zet_rol <e-mail> beheerder`.
- **Privacyverklaring:** die vermeldt dat een gedeelde reflectie zichtbaar is voor de eigen leraar en voor de beheerder.
