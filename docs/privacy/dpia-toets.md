# DPIA-toets hanumanchalisa.nl

Is een gegevensbeschermingseffectbeoordeling (DPIA, AVG artikel 35) nodig? En zo ja: de DPIA zelf, beknopt. Volgens P14 A.

> Dit is geen juridisch advies. Concept door Claude (#53). Loes besluit, en laat dit samen met de privacyverklaring toetsen vóór livegang.

**Laatst bijgewerkt:** 8 december 2026. Opnieuw doen bij een grote wijziging (nieuwe verwerker, ander AI-model, veel meer studenten) en jaarlijks (P14 D).

## 1. De toets

De Europese toezichthouders noemen negen kenmerken van een verwerking met een hoog risico. Bij twee of meer is een DPIA in de regel nodig.

| Kenmerk | Hier? | Waarom |
| --- | --- | --- |
| Beoordelen of scoren van personen | Nee | Oefenresultaten zijn voor de student en de leraar, zonder gevolgen buiten het leren |
| Automatische besluiten met grote gevolgen | Nee | De gids gaat 24 uur uit na drie geweigerde vragen (FR-GDS-14). Dat is automatisch, maar kort en zonder gevolgen buiten de gids |
| Stelselmatig volgen | Nee | Geen tracking; alleen voortgang die de student zelf maakt |
| **Bijzondere persoonsgegevens** | **Ja** | Reflecties en vragen aan de gids kunnen iets zeggen over iemands geloof (artikel 9) |
| Op grote schaal | Nee | Een kleine groep studenten en een paar leraren |
| Gegevens combineren | Nee | Geen koppeling met andere bronnen |
| Kwetsbare personen | Nee | Studenten zijn 16 jaar of ouder (FR-ACC-02) |
| **Nieuwe technologie** | **Ja** | De gids gebruikt een taalmodel (Mistral) dat vragen van studenten verwerkt |
| Belemmeren van rechten of diensten | Nee | Downloaden en verwijderen kan zelf, in Mijn account |

**Uitkomst:** twee kenmerken. **Advies: een DPIA uitvoeren.** Omdat de verwerking klein is, volstaat een beknopte DPIA; die staat hieronder.

## 2. Beknopte DPIA

### Wat er gebeurt

Studenten leren de Hanuman Chalisa: ze lezen per vers, oefenen, schrijven reflecties en stellen vragen aan een AI-gids. Een leraar begeleidt. Alle verwerkingen staan in `verwerkingsregister.md`, de verwerkers in `verwerkers.md`.

### Nodig en in verhouding

- **Doel:** leren en begeleiden. Elk gegeven heeft een rol daarin (ADR 0008: zo weinig mogelijk gegevens).
- **Grondslag:** uitdrukkelijke toestemming bij het aanmelden, en een aparte toestemming voor de gids. Beide in te trekken.
- **Minimaal:** geen adres, geboortedatum of telefoonnummer; alleen naam, e-mailadres en "hoe gevonden". Mails bevatten alleen een link.
- **Bewaren:** zolang het account bestaat; na 13 maanden zonder inloggen automatisch weg (FR-PRV-03). Logboek en beveiligingslog 90 dagen, back-ups 30 dagen.
- **Rechten:** inzien en downloaden in Mijn gegevens, verwijderen in Mijn account, overige verzoeken via info@ (P14 B).

### Risico's en maatregelen

| Risico voor de student | Kans zonder maatregel | Maatregelen | Rest |
| --- | --- | --- | --- |
| Een ander leest reflecties over geloofsbeleving | Middel | Reflecties privé, delen per reflectie en intrekbaar; rechten op de server per scherm, met toegangstests tussen twee studenten (SEC-TOE-05); de leraar ziet alleen de eigen studenten | Laag |
| Een inbraak geeft toegang tot alle gegevens | Laag | Beveiligingsnorm ASVS niveau 2 (ADR 0020); afremmen bij foute pogingen; tweestapsverificatie verplicht voor leraren; eigen containers; geheimen alleen op de server; automatische beveiligingsupdates | Laag |
| Vragen aan de gids komen buiten de EU of worden gebruikt voor training | Middel | Mistral via het EU-endpoint; verwerkersovereenkomst; nagaan dat API-gegevens niet voor training dienen (`verwerkers.md`) | Laag, als dat nagaan klopt |
| Een student typt gevoelige gegevens in de gids | Middel | Tip bij het invoerveld (FR-GDS-08); aparte toestemming met uitleg; de leraar leest gesprekken nooit mee, ook niet bij signalering | Middel: de student beslist zelf wat die typt |
| De gids geeft een schadelijk of fout antwoord | Middel | Antwoorden alleen op basis van de inhoud van het vers; controle op inhoud vóór en na; verwijzing naar hulp bij kwetsbare vragen (FR-GDS-07); evaluatie (P16) | Laag |
| Een back-up lekt | Laag | Versleuteld met age; de sleutel van de server kan alleen toevoegen, niet lezen of wissen (ADR 0031) | Laag |
| Gegevens blijven onnodig lang bewaard | Middel | Verwijderen in Mijn account; inactieve accounts automatisch weg; vaste termijnen voor log en back-ups | Laag |

### Conclusie

Met deze maatregelen is het restrisico laag, met één uitzondering: wat een student zelf in de gids typt. Dat blijft de keuze van de student, met een duidelijke tip en uitleg. Een voorafgaande raadpleging van de Autoriteit Persoonsgegevens (artikel 36) lijkt daarom niet nodig.

**Open vóór livegang:** de verwerkersovereenkomsten en het punt over training bij Mistral (`verwerkers.md`). Daarna besluit Loes over deze DPIA.

**Besluit Loes:** _nog niet genomen_
