# E9 — SEO en AI-vindbaarheid

Hoe hanumanchalisa.nl vindbaar wordt in Google en in AI-zoeksystemen (ChatGPT, Perplexity, Gemini, AI Overviews). Zie [ADR 0042](../adr/0042-ai-crawlerbeleid-en-llmstxt.md) voor het besluit over welke crawlers toegang krijgen.

## Uitgangspunt: wat is publiek, wat is besloten

Het leerpad (de 43 verzen met hun zes lagen, de gids, reflecties) is voor ingeschreven studenten en blijft achter een account — dat is geen marketingcontent en wordt niet geïndexeerd (sluit aan bij NFR-PRV-01 t/m 05: geen persoonsgegevens of leerinhoud van studenten naar buiten). SEO en AI-vindbaarheid gelden voor de **publieke pagina's**: welkomst-/landingspagina, aanmelden, uitleg over de methode, privacyverklaring, voorwaarden, toegankelijkheidsverklaring en vergelijkbare openbare pagina's.

**Beslispunt voor Loes:** een AI-systeem kan alleen citeren wat het kan lezen. Met uitsluitend besloten leerinhoud heeft Google of een AI-gids weinig om naar te verwijzen. Een publieke voorbeeldpagina (bijvoorbeeld één vers met een eerste laag, of korte artikelen over de Hanuman Chalisa) zou de vindbaarheid sterk vergroten, maar is een inhoudelijke keuze — geen technische. Dit document gaat uit van de huidige situatie (alleen de vaste publieke pagina's); wordt hiervoor gekozen, dan komt er een aanvulling.

## VND-TEC — Techniek

| Nr | Eis | Toetsbaar als |
| --- | --- | --- |
| VND-TEC-01 | `robots.txt` staat zoekmachine- en AI-crawlers toe op de publieke pagina's en sluit het besloten leerpad uit (`/leerpad/`, `/vers/`, `/account/`, `/leraar/`) | Test leest `robots.txt` en controleert toegestane en geweigerde paden |
| VND-TEC-02 | `/llms.txt` op de root: een markdown-bestand dat in het kort zegt wat de app is en alleen naar publieke pagina's linkt, nooit naar besloten content | Test controleert dat het bestand bestaat, geldig markdown is en geen besloten pad bevat |
| VND-TEC-03 | XML-sitemap (`/sitemap.xml`) met alleen publieke pagina's, automatisch bijgewerkt bij een nieuwe publieke pagina | Test vergelijkt sitemap met de lijst publieke routes (`kern.rechten`, regel `openbaar`) |
| VND-TEC-04 | Elke publieke pagina heeft JSON-LD `Organization`/`WebSite`-schema met de naam "hanumanchalisa.nl", zonder persoonsnaam (sluit aan bij de bestaande regel dat de app Loes nergens noemt, `kern/tests/test_geen_naam.py`) | Test ontleedt het JSON-LD en weigert een persoonsnaam |
| VND-TEC-05 | Publieke uitlegpagina's hebben `FAQPage`-schema waar de inhoud al in vraag-antwoordvorm staat | Handmatige controle bij elke nieuwe publieke pagina (P04) |
| VND-TEC-06 | Elke pagina heeft een unieke `<title>` en meta-description, en een `rel="canonical"` | Test controleert op duplicaten over alle publieke routes |
| VND-TEC-07 | Taal- en regio-attribuut (`lang="nl"`, voorbereid op `en` zoals ADR 0021) staat op elke pagina | Test leest het `html`-element |
| VND-TEC-08 | Core Web Vitals voor publieke pagina's binnen de bestaande norm van NFR-PRF-02 (Lighthouse-prestatie ≥ 90 op mobiel); geen aparte, zwaardere norm nodig | Lighthouse-meting (P04), zelfde meting als NFR-PRF-02 |
| VND-TEC-09 | Content op publieke pagina's blijft leesbaar met JavaScript uit (sluit aan bij NFR-GBR-06) | Test met JavaScript uit |
| VND-TEC-10 | `llms.txt`, structured data en sitemap zijn statische, zelf gehoste bestanden; geen extern analytics- of SEO-script (sluit aan bij NFR-PRV-03, CSP alleen eigen domein) | CSP-test (E4) blijft ongewijzigd groen |

## VND-INH — Inhoud

| Nr | Eis | Toetsbaar als |
| --- | --- | --- |
| VND-INH-01 | Een publieke uitlegpagina begint met een kort antwoord op zichzelf (2–3 zinnen) vóór de verdieping — zodat een AI-systeem die ene alinea op zich kan citeren | Redactionele controle door Loes (P04) |
| VND-INH-02 | Namen voluit en eenduidig: "Hanuman Chalisa", versnummers, "Tulsidas" e.d., niet alleen "dit vers" of "de tekst" als enige verwijzing | Redactionele controle door Loes |
| VND-INH-03 | Geen letterlijke overname van beschermde vertalingen of bronteksten op publieke pagina's; duiding in eigen woorden met bron (zelfde regel als `skill/references/tekst.md` en P18) | Redactionele controle door Loes |

## Wijzigingen

| Datum | Wijziging |
| --- | --- |
| 2026-12-12 | Eerste versie (#192), met het beslispunt publiek/besloten voor Loes |
