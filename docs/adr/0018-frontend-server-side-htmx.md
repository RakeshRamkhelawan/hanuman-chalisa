# 0018. Frontend: server-side pagina's met HTMX

- **Status:** Geaccepteerd
- **Datum:** 2026-12-04
- **Besloten door:** Loes

## Context

De frontend moet veilig zijn (bijzondere persoonsgegevens, ASVS 5.0 niveau 2), toegankelijk (WCAG 2.1 AA) en onderhoudbaar door één eigenaar zonder programmeerervaring, met Claude als bouwer. De interactie is beperkt: lagen openen, reflecties opslaan, gidsvragen stellen, oefenen.

## Besluit

Django-templates maken de pagina's op de server. HTMX (zelf gehost, vaste versie) voegt interactie toe zonder aparte JavaScript-app. Eigen CSS met ontwerptokens, geen CSS-framework en geen Node.js-build. Basisfuncties werken ook zonder JavaScript.

## Overwogen alternatieven

- Losse JavaScript-app (React of Vue) met een API: rijkere interactie, maar twee codebases, tokens in de browser, meer beveiligingswerk en meer onderhoud.
- Alpine.js of vergelijkbaar erbij: niet nodig voor de huidige eisen; kan later in een nieuw ADR.
- CSS-framework (Tailwind, Bootstrap): vraagt een build-stap of veel ongebruikte code; eigen tokens passen beter bij de eigen stijl.

## Gevolgen

Eén codebasis, rechten op één plek, kleine aanvalsruimte, goed toegankelijk. Zeer rijke interactie (zoals slepen of animaties) is bewerkelijker; dat is voor deze app niet nodig.
