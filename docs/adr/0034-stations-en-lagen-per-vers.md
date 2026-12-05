# 0034. Stations naar thema, en zes lagen langs lichaam, gevoel, verstand en ziel

- **Status:** Geaccepteerd
- **Datum:** 2026-12-05
- **Besloten door:** Loes

## Context

De blauwdruk noemt 6 stations en per vers 6 lagen (FR-VRS-02), maar niet welke verzen bij welk station horen, of wat er in elke laag komt. Loes wil dat studenten de Chalisa niet alleen leren, maar ook de mystieke en wetenschappelijke betekenis meekrijgen: lichamelijk, emotioneel, psychologisch en spiritueel (#33).

## Besluit

**Stations naar thema**, volgens de opbouw van de Chalisa zelf (`skill/references/contemplatie.md`):

| Station | Verzen | Thema |
| --- | --- | --- |
| 1 | D1, D2, 1–5 | De spiegel poetsen; wie Hanuman is |
| 2 | 6–10 | Zijn aard: deugd, dienst, klein en groot |
| 3 | 11–15 | Het levenskruid en Rama's omhelzing |
| 4 | 16–20 | Wat hij deed: Sugriva, de zon, de ring, de oceaan |
| 5 | 21–30 | De wachter: bescherming en de Naam |
| 6 | 31–40, SD | De gaven en het wonen in het hart |

**Elke laag heeft een vaste kant van de mens**, naar de vijf omhulsels (*pañca kośa*) uit de Taittiriya Upanishad, een indeling die in India ook in het onderwijs wordt gebruikt: klank = lichaam en adem, woord = verstand, verhaal = gevoel, stemmen = verstand en traditie, binnenkant = psychologie en ziel, stilte = ziel.

**Elke laag eindigt met iets kleins om te doen.** Een regel uit het hoofd opzeggen helpt beter dan hem herlezen (Karpicke en Roediger), en opschrijven wat iets met je doet helpt om er betekenis aan te geven (Pennebaker). Stilte eindigt met een vraag en een regel om op de adem te herhalen.

**Wetenschap eerlijk.** Waar het past, noemt de laag stemmen wat onderzoek laat zien: langzaam reciteren brengt de adem naar ongeveer zes keer per minuut (Bernardi e.a., BMJ 2001), en het herhalen van een woord maakt het piekerende netwerk in de hersenen stiller (Berkovich-Ohana e.a., 2015). Dat zijn kleine studies over reciteren in het algemeen; over de Hanuman Chalisa zelf is geen goed onderzoek gevonden, en dat staat er dan ook bij.

De lagen staan per station in `skill/lagen/station-<n>.md`, in de vorm die `skill/lagen/README.md` beschrijft. Loes keurt elk station goed met een eigen pull request.

## Overwogen alternatieven

- **Gelijke stations van zeven verzen:** even zwaar per station, maar de grenzen vallen midden in een thema.
- **Lagen zonder vaste kant:** vrijer schrijven, maar dan is niet te zien of lichaam, gevoel, verstand en ziel elk aan bod komen.
- **Een aparte laag voor wetenschap:** dat zou de zes lagen van FR-VRS-02 veranderen en per vers vaak leeg blijven.

## Gevolgen

De stationsindeling ligt vast voor #34 (oefenvragen), #36 (mijn pad) en #39 (oefenen); de test `app/inhoud/tests/test_lagenbestanden.py` bewaakt haar. Een andere indeling of een nieuwe laag is een functiewijziging (P15): een nieuw ADR.

## Bronnen

- Bernardi e.a., *Effect of rosary prayer and yoga mantras on autonomic cardiovascular rhythms*, BMJ 2001: https://pubmed.ncbi.nlm.nih.gov/11751348/
- Berkovich-Ohana e.a., *Repetitive speech elicits widespread deactivation in the human cortex*, Brain and Behavior 2015: https://pubmed.ncbi.nlm.nih.gov/26221571/
- Karpicke en Roediger, retrieval practice: https://www.gwern.net/doc/psychology/spaced-repetition/2010-karpicke.pdf
- Expressive writing (Pennebaker), samenvatting Greater Good: https://ggia.berkeley.edu/practice/expressive_writing
- Panchakosha in het Indiase onderwijs (NCF-FS 2022): https://aasoka.com/blog/?p=914
- Devdutt Pattanaik over de Chalisa: https://devdutt.com/?p=26513
