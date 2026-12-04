# E8 — Ontwerpsysteem (richting A · Tempelboekje)

Goedgekeurd door Loes op 4 december 2026 (ADR 0024). Bron: het ontwerpcanvas "Ontwerp hanumanchalisa.nl" (https://claude.ai/artifact/8x1hWe7PAiaTKF8gMJx6vA), schermen Welkom, Aanmelden, Mijn pad, Versscherm, Gids, Mijn reflecties en Leraarsoverzicht. De bouw volgt dit document; afwijken alleen via P06.

## 1. Kleuren (ontwerptokens)

In code staan deze als CSS-variabelen in één bestand (`static/css/tokens.css`); elders geen vaste kleurcodes (STD-12).

| Token | Waarde | Gebruik |
| --- | --- | --- |
| `--kleur-saffraan-diep` | `#B4380F` | Kopbalk, actieve laag, actieve navigatie, zijmenu leraar |
| `--kleur-saffraan` | `#E89A2C` | Primaire knop (met donkere tekst) |
| `--kleur-goud` | `#B7791F` | Afgerond-cirkel, voortgang |
| `--kleur-goud-lijn` | `#D6A84A` | Ornamentlijnen, rand van gelezen lagen |
| `--kleur-goud-licht` | `#F2C14E` | Stralenkrans in de kopbalk (decoratie), tellers in zijmenu |
| `--kleur-goud-zacht` | `#F7E7C4` | Achtergrond gelezen laag |
| `--kleur-creme` | `#FBF3E4` | Pagina-achtergrond |
| `--kleur-kaart` | `#FFFAF0` | Kaarten, formulieren, onderste navigatie |
| `--kleur-rand` | `#E4CFA6` | Randen van kaarten |
| `--kleur-scheiding` | `#EBDDBF` | Dunne lijnen binnen kaarten, lege voortgangsbalk |
| `--kleur-info` | `#F3E6CC` | Tipvlakken, reactie van de leraar |
| `--kleur-tekst` | `#2B1D14` | Hoofdtekst |
| `--kleur-tekst-zacht` | `#5C4535` | Hulptekst, datums |
| `--kleur-tekst-midden` | `#4A3527` | Transliteratie, inactieve navigatie |
| `--kleur-indigo` | `#1E2A78` | Devanagari, koppen op crème, links, secundaire knop, vraag van student in gids |
| `--kleur-indigo-hover` | `#121A55` | Links bij aanwijzen |
| `--kleur-invoerrand` | `#8C7656` | Rand van invoervelden |
| `--kleur-fout` | `#9A2E0A` | Foutmeldingen, labels van opdrachten |
| `--kleur-goed-vlak` / `--kleur-goed-tekst` | `#E3EEDB` / `#2F5A1E` | Badge "Actief" |
| `--kleur-let-op-vlak` / `--kleur-let-op-tekst` | `#FBE3D3` / `#8A2A08` | Badge "Staat stil" |
| `--kleur-nieuw-vlak` | `#E6E8F5` | Badge "Nieuw" (tekst indigo) |
| `--kleur-op-saffraan` | `#FBF3E4` | Tekst op de kopbalk |

**Contrast (WCAG 2.1 AA):** elke tekstcombinatie haalt minstens 4,5 : 1 en wordt automatisch gecontroleerd (P17). Berekend op 4 december 2026:

| Combinatie | Contrast |
| --- | --- |
| Tekst op crème | 14,8 : 1 |
| Tekst-zacht op crème / info / kaart | 8,1 / 7,2 / 8,6 : 1 |
| Indigo op crème / info | 11,5 / 10,3 : 1 |
| Crème op saffraan-diep (kopbalk) | 5,4 : 1 |
| Saffraan-diep op kaart (actieve navigatie) | 5,8 : 1 |
| Tekst op saffraan (primaire knop) | 7,1 : 1 |
| Fout op kaart / crème | 7,3 / 6,9 : 1 |
| Badges goed / let op / nieuw | 6,7 / 7,1 / 10,4 : 1 |
| Invoerrand op wit (niet-tekst, norm 3 : 1) | 4,3 : 1 |

Goud-tinten (`#F7D98A`, goud-licht) halen op saffraan-diep geen 4,5 : 1 en worden daar dus niet voor tekst gebruikt (aangepast in het welkomscherm: Devanagari in crème). Goud en goud-licht nooit als tekstkleur op crème. Status nooit alleen via kleur: altijd een woord of pictogram erbij.

## 2. Typografie

| Rol | Lettertype | Gewicht | Grootte (telefoon / computer) |
| --- | --- | --- | --- |
| Paginatitel (h1) | Cormorant Garamond | 700 | 34 px / 40 px |
| Sectiekop (h2) | Cormorant Garamond | 600–700 | 23–27 px / 28 px |
| Lopende tekst | Source Serif 4 | 400 | 17–18 px, regelafstand 1,5–1,6 |
| Nadruk, knoppen, labels | Source Serif 4 | 600 | 15–17 px |
| Hulptekst, datums | Source Serif 4 | 400 | 14–15 px |
| Devanagari | Noto Serif Devanagari | 500–600 | 25 px (vers), 16–22 px (klein), regelafstand 1,65 |
| Transliteratie | Source Serif 4 cursief | 400 | 17 px |

- Alle drie de lettertypen hebben een open licentie (SIL Open Font License) en worden **zelf gehost** (geen Google Fonts in productie; CSP, NFR-PRV-03). Alleen de gebruikte gewichten en tekensets (Latijn incl. diakritische tekens voor IAST; Devanagari).
- Devanagari altijd met `lang="hi"`.
- Minimale tekstgrootte 14 px; leestekst nooit kleiner dan 17 px.

## 3. Ruimte, vormen en maten

| Token | Waarde |
| --- | --- |
| Ruimteschaal | 4 · 8 · 12 · 16 · 20 · 24 · 32 px |
| Paginamarge telefoon | 16 px (kaarten), 20 px (tekst) |
| Hoekafronding | kaart 14 px · knop 12 px · invoer 10 px · laag-chip 22 px · badge 12 px |
| Aanraakdoel | minimaal 44 × 44 px; primaire knop 52 px hoog |
| Breedte | telefoon eerst (vanaf 320 px); leesbreedte max. ca. 680 px; leraarsscherm max. 1040 px inhoud |
| Schaduw | alleen de "boekrand" onder de verskaart: `0 2px 0 var(--kleur-rand)`; verder geen schaduwen |

## 4. Ornamenten en pictogrammen

- **Stralenkrans** (cirkels en stralen) in de kopbalk, 35% dekking, decoratief (`aria-hidden`).
- **Lotus** tussen Devanagari en transliteratie, in goud-lijn.
- **Pictogrammen:** eigen lijnpictogrammen (SVG, lijndikte 1,6–2), `currentColor`; geen emoji, geen pictogrammenbibliotheek van derden. Set: pad, reflectie, reciteren, account, gids (tekstballon), slot (privé), vinkje, info, waarschuwing, pijl terug/verder, versturen, lotus.
- **Geen** foto's of prenten met onbekende rechten (ADR 0015).

## 5. Componenten

| Component | Beschrijving | Gebruikt op |
| --- | --- | --- |
| Kopbalk | Saffraan-diep, crème tekst, stralenkrans, terug-link (44 px), titel h1, ondertitel | Alle studentschermen |
| Verskaart | Kaart die 14 px over de kopbalk valt; Devanagari, lotus, transliteratie, vertaling; gecentreerd | Versscherm |
| Primaire knop | Saffraan, donkere tekst, 52 px, afronding 12 | Overal één per scherm |
| Secundaire knop | Indigo rand 1,5 px, indigo tekst | Welkom, alternatieven |
| Laag-chip | 3 per rij; staten: *gelezen* (goud-zacht + vinkje), *actief* (saffraan-diep, crème tekst, `aria-current`), *open* (kaart, rand) | Versscherm |
| Stationregel | Cirkel met nummer (open), saffraan-rand (huidig, met voortgangsbalk), goud met vinkje (afgerond) | Mijn pad |
| Opdrachtkaart | Label in fout-kleur met datum, tekst, actie-link | Mijn pad |
| Tegels | Twee tegels naast elkaar: "Verder waar je was" (saffraan) en "Vers van de dag" (kaart) | Mijn pad |
| Formulierveld | Label boven het veld (vet), veld 48 px, hulptekst eronder, fout met pictogram en `role="alert"` | Aanmelden, account |
| Selectievakje | 24 px, saffraan-diep, label ernaast, aanklikbaar | Aanmelden, reflecties |
| Tipvlak | Info-kleur, pictogram links, korte tekst | Gids, aanmelden, leraar |
| Gidsgesprek | Vraag: indigo, rechts; antwoord: kaart met rand, links, met bronregel; `aria-live="polite"` | Gids |
| Reflectiekaart | Titel (vers), datum, tekst, onderbalk met delen/privé, optioneel reactie van leraar | Mijn reflecties |
| Onderste navigatie | 4 items (Pad, Reflecties, Reciteren, Account), pictogram + label, actief in saffraan-diep | Studentschermen |
| Zijmenu leraar | Saffraan-diep, items 44 px, actief crème met saffraan tekst, tellers in goud-licht | Leraar |
| Kerncijfer | Kaart met label en groot getal | Leraar |
| Tabel | Kaart met kopregel, rijen met dunne lijn, horizontaal scrollbaar op smal scherm | Leraar |
| Badge | Actief / Staat stil / Nieuw, altijd met tekst (en pictogram) | Leraar |
| Voettekst | Links naar privacy, voorwaarden, toegankelijkheid, doneren (alleen als ingesteld) | Openbaar |

## 6. Gedrag

- Animaties: alleen korte overgangen (≤ 200 ms) bij openen van een laag; uit bij "verminderde beweging".
- Focus: zichtbare rand van 3 px in indigo met 2 px ruimte, op alle bedienbare elementen.
- Laden (gids): drie stipjes in goud met de tekst "De gids denkt na…", voor schermlezers aangekondigd.
- Leeg: elke lijst heeft een vriendelijke lege toestand (bijv. "Nog geen reflecties. Schrijf je eerste bij een vers.").

## 7. Nog uit te werken in de bouw (zelfde stijl)

Inloggen, wachtwoord vergeten, station-overzicht, oefenen, woordenlijst/leerkaarten, reciteren, berichten, Mijn account (incl. tweestapsverificatie, downloaden, verwijderen), leraar: student-detail, opdracht geven, feedback, aanmeldingen. Deze volgen de componenten hierboven; Loes ziet ze per bouwstap op de testomgeving.
