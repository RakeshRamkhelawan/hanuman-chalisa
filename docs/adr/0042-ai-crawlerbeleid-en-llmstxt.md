# 0042. AI-crawlerbeleid en `llms.txt`

- **Status:** Voorgesteld
- **Datum:** 2026-12-12
- **Besloten door:** Loes

## Context

Sinds 2026 lezen niet alleen Googlebot en Bingbot websites, maar ook crawlers van AI-zoeksystemen (GPTBot van OpenAI, ClaudeBot van Anthropic, PerplexityBot, Google-Extended voor Gemini). Daarnaast is `llms.txt` ontstaan: een markdown-bestand op de root dat kort samenvat wat een site is, naast `robots.txt` (dat regelt wie mag binnenkomen) en `sitemap.xml` (dat alle pagina's opsomt).

Issue #192 (E9) vroeg om dit uit te werken voor hanumanchalisa.nl. De app heeft een duidelijke scheiding: een klein aantal publieke pagina's (welkom, aanmelden, uitleg, privacy) en een groot besloten deel (het leerpad, met persoonlijke voortgang en reflecties van studenten). NFR-PRV-01 t/m 05 verbieden dat persoonsgegevens of leerinhoud van studenten naar buiten lekken.

## Besluit

1. **`robots.txt` staat crawlers toe** (zoekmachines én AI-crawlers) **op de publieke pagina's**, en wijst het besloten leerpad, accountpagina's en de leraarsomgeving af met `Disallow`. Geen enkele crawler wordt categorisch geweigerd: een AI-crawler die zich aan `robots.txt` houdt, mag dezelfde publieke pagina's lezen als Googlebot.
2. **`/llms.txt` komt er**, met een korte beschrijving van de app en alleen koppelingen naar de publieke pagina's. Het bestand wordt handmatig bijgewerkt bij een nieuwe publieke pagina (geen aparte build-stap; er zijn er maar een paar).
3. **Geen uitzondering voor trainingscrawlers versus zoekcrawlers.** Cloudflare-onderzoek laat zien dat het grootste deel van AI-crawlerverkeer trainingscrawlers zijn, niet de crawlers die een actuele AI-zoekvraag beantwoorden. Omdat alleen publieke, niet-persoonlijke pagina's opengesteld worden, is dit onderscheid hier niet nodig: er valt niets gevoeligs te verzamelen.
4. **Het besloten leerpad blijft dicht** voor elke crawler, ook een AI-crawler, via `Disallow` in `robots.txt` én doordat de pagina's een account vereisen (dus sowieso niet leesbaar zonder in te loggen).

## Overwogen alternatieven

- **Alle crawlers weigeren:** maakt de app onvindbaar in Google en in AI-zoeksystemen; in strijd met het doel van dit ADR.
- **Alleen Googlebot toestaan, AI-crawlers weigeren:** sluit de app uit van een groeiend deel van hoe mensen tegenwoordig zoeken (AI Overviews, ChatGPT-zoekfunctie, Perplexity), zonder dat het privacy oplevert — de opengestelde pagina's zijn toch al publiek.
- **Het hele leerpad publiek en indexeerbaar maken** (voor meer AI-citaties): in strijd met NFR-PRV en met het idee dat het leerpad voor ingeschreven studenten is; geen onderdeel van dit besluit.

## Gevolgen

- `robots.txt` en `/llms.txt` zijn statische bestanden in de repository (geen externe dienst, dus geen uitzondering op NFR-PRV-03 nodig).
- Een nieuwe publieke pagina vraagt een korte toevoeging aan `llms.txt` en de sitemap; dit komt in de "Klaar als" van zo'n issue te staan (E6).
- Blijft de hoeveelheid publieke content klein (zoals nu), dan blijft ook de AI-vindbaarheid beperkt: er is weinig om te citeren. Zie het beslispunt in E9 over een publieke voorbeeldpagina.

## Wijzigingen

| Datum | Wijziging |
| --- | --- |
| 2026-12-12 | Eerste versie (#192) |
