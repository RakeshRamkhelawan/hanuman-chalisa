# P17 — Toegankelijkheid toetsen

**Doel:** de app voldoet aan WCAG 2.1 niveau AA en is goed te gebruiken voor iedereen, ook met een schermlezer, alleen het toetsenbord of vergroting.
**Eigenaar:** Loes · **Uitvoerder:** Claude (automatisch en checklist), Loes (handmatig) · **Hoort bij:** ADR 0015

## Wanneer

- Bij elk nieuw of gewijzigd scherm (onderdeel van P01).
- Volledige toets vóór livegang (stap 10).

## Automatisch (Claude)

- axe-core-controle op elk scherm in de routetests: geen fouten van niveau "serious" of "critical".
- Kleurcontrast van het kleurenpalet berekend: tekst minstens 4,5:1, grote tekst en knoppen minstens 3:1.

## Checklist per scherm

- [ ] Te bedienen met alleen het toetsenbord (Tab, Enter, Spatie, Esc), in een logische volgorde
- [ ] Focus altijd zichtbaar
- [ ] Koppen in de juiste volgorde (h1, h2, …); elke pagina een duidelijke titel
- [ ] Formulieren: elk veld een zichtbaar label; foutmeldingen in tekst, bij het veld
- [ ] Devanagari gemarkeerd als Hindi (`lang="hi"`), transliteratie leesbaar
- [ ] Afbeeldingen en ornamenten: beschrijving, of als decoratie gemarkeerd
- [ ] Niets alleen via kleur (bijv. afgerond = goud én vinkje)
- [ ] Werkt bij 200% vergroting zonder horizontaal scrollen
- [ ] Werkt op een telefoon (smal scherm)
- [ ] Beweging uit bij "verminderde beweging" in het systeem
- [ ] AI-gids: nieuwe antwoorden worden door een schermlezer voorgelezen

## Het hele pad zonder muis (Claude, vóór livegang)

Sinds ADR 0036 test Claude dit, niet Loes. De browsertest `test_hele_pad_met_alleen_het_toetsenbord` (`app/kern/tests/test_browser.py`) doorloopt aanmelden → inloggen → reflectie → gids met alleen Tab, Spatie, pijltjes en Enter. Hij controleert bij elke stap dat de focus zichtbaar is, dat het lokveld geen focus krijgt, en dat het antwoord van de gids in een `aria-live`-gebied komt (een schermlezer leest het voor).

Een echte schermlezer (VoiceOver of Verteller) kan Claude niet bedienen. Loes mag dat altijd zelf proberen; het is geen voorwaarde voor livegang.

## Toegankelijkheidsverklaring

Bij livegang een korte verklaring op de site: welk niveau wordt nagestreefd, bekende beperkingen, en hoe iemand een probleem meldt (info@hanumanchalisa.nl).
