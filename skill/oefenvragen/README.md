# Oefenvragen per station

Meerkeuzevragen bij elk station (FR-OEF-01, #34). Eén bestand per station; Loes keurt elk station goed voordat het in de app komt. `manage.py importeer_inhoud` leest deze bestanden in, herhaalbaar en zonder aanpassingen van Loes in de database te overschrijven.

## Wat er gevraagd wordt

Woordbetekenis, het verhaal, welke leraar wat zegt en de innerlijke les. Nooit naar geloof of ervaring: daar is geen goed of fout antwoord. Beloftes uit de tekst (phalaśruti) zijn traditie, geen garantie.

## Vorm van een bestand

```markdown
# Oefenvragen · Station 1 · De spiegel poetsen

## 1

De vraag.

- [ ] Een fout antwoord
- [x] Het juiste antwoord
- [ ] Nog een fout antwoord

**Uitleg:** waarom dit het juiste antwoord is. (vers D1)
```

- Per bestand 5 tot 10 vragen, genummerd vanaf 1. Het nummer is de sleutel in de database: hernummer een goedgekeurde vraag niet, maar voeg een nieuwe achteraan toe.
- Per vraag 3 tot 5 opties, precies één met `[x]`. Zet het juiste antwoord niet steeds op dezelfde plek.
- De uitleg eindigt met het vers waar de vraag over gaat.
