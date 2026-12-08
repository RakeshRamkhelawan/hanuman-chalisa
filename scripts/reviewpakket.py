"""Maakt het reviewpakket voor een tweede AI-model (P05, ADR 0017): uitleg, toegangsregels,
de risicovolle code en de vaste reviewvragen, in één Markdown-bestand.

Gebruik: python scripts/reviewpakket.py review/JJJJ-MM-DD-onderwerp.md
"""

import re
import sys
from pathlib import Path

HOOFD = Path(__file__).resolve().parent.parent

# Risicovol volgens P05: inloggen, rechten, verwijderen, de AI-gids, en elke view met
# gegevens van studenten. Geen tests, migraties of leerinhoud.
BESTANDEN = [
    "compose.yml",
    "Dockerfile",
    "app/config/settings/base.py",
    "app/config/settings/prod.py",
    "app/config/urls.py",
    "app/kern/rechten.py",
    "app/kern/middleware.py",
    "app/kern/beveiliging.py",
    "app/kern/logboek.py",
    "app/kern/beheer.py",
    "app/kern/views.py",
    "app/accounts/models.py",
    "app/accounts/forms.py",
    "app/accounts/views.py",
    "app/accounts/middleware.py",
    "app/accounts/apparaat.py",
    "app/accounts/afremmen.py",
    "app/accounts/wachtwoord.py",
    "app/accounts/hashers.py",
    "app/privacy/gegevens.py",
    "app/privacy/views.py",
    "app/gids/models.py",
    "app/gids/views.py",
    "app/gids/vraag.py",
    "app/gids/opdracht.md",
    "app/leerpad/views.py",
    "app/leerpad/templatetags/opmaak.py",
    "app/reflecties/views.py",
    "app/oefenen/views.py",
    "app/reciteren/views.py",
    "app/feedback/views.py",
    "app/begeleiding/views.py",
]

INLEIDING = """\
**hanumanchalisa.nl** is een Django 5.2-app (Python 3.13, PostgreSQL 17) waarin studenten de
Hanuman Chalisa leren: verzen lezen, oefenen, reciteren, reflecties schrijven en vragen stellen
aan een AI-gids (Mistral, EU-endpoint). Eén leraar volgt de studenten. Reflecties kunnen iets
zeggen over iemands geloof: bijzondere persoonsgegevens onder de AVG.

Draait in Docker achter Caddy (TLS) op een gedeelde server. Elke view heeft een regel uit
`kern.rechten` (`openbaar`, `ingelogd`, `leraar`); zonder regel geeft de middleware 404. De
leraar heeft tweestapsverificatie. Er zijn geen betalingen.

**Onderwerp:** volledige beveiligingsreview vóór livegang.

**Al gedaan:** toegangstests per regel hieronder, Bandit, pip-audit, Gitleaks, een OWASP ZAP-scan
(zonder account, als student en als leraar: niets middel of hoog) en een ASVS 5.0 niveau 2-
checklist. Bekende open punten staan in issues en hoeven niet opnieuw gemeld te worden: een
databasegebruiker met superuserrechten, http tussen Caddy en de app op een gedeeld Docker-
netwerk, herstelcodes als SHA-256 zonder salt, geen lijst met contextwoorden voor wachtwoorden.

Dit pakket bevat geen geheimen en geen gebruikersgegevens: geheimen komen uit omgevings-
variabelen.
"""

OPDRACHT = (
    "Beoordeel deze code als ervaren beveiligingsreviewer. Beantwoord elke vraag. Geef per "
    "bevinding: bestand, regel, ernst (hoog/middel/laag), uitleg en voorstel."
)


def sectie(tekst: str, kop: str) -> str:
    """De tekst onder een Markdown-kop, tot de volgende kop van hetzelfde of een hoger niveau."""
    niveau = kop.split(" ")[0]
    m = re.search(rf"^{re.escape(kop)}\n(.*?)(?=^#{{1,{len(niveau)}}} |\Z)", tekst, re.M | re.S)
    if not m:
        raise SystemExit(f"Kop niet gevonden: {kop}")
    return m.group(1).strip()


def taal(pad: str) -> str:
    return {".py": "python", ".md": "markdown", ".yml": "yaml"}.get(Path(pad).suffix, "")


def pakket() -> str:
    blauwdruk = (HOOFD / "docs/blauwdruk.md").read_text(encoding="utf-8")
    p05 = (HOOFD / "docs/procedures/P05-code-review-met-ai.md").read_text(encoding="utf-8")
    delen = [
        "# Reviewpakket hanumanchalisa.nl\n",
        f"> Opdracht voor de reviewer: {OPDRACHT}\n",
        "## De app\n",
        INLEIDING,
        "## Toegangsregels (uit de blauwdruk)\n",
        sectie(blauwdruk, "## Toegangsregels en tests") + "\n",
        "## Reviewvragen\n",
        sectie(p05, "## Vaste reviewvragen") + "\n",
        "## Code\n",
    ]
    for pad in BESTANDEN:
        inhoud = (HOOFD / pad).read_text(encoding="utf-8").replace("\r\n", "\n").rstrip()
        delen.append(f"### `{pad}`\n\n````{taal(pad)}\n{inhoud}\n````\n")
    delen += [
        "## Besluiten per bevinding\n",
        "_In te vullen na de review (P05 stap 5): opgelost in commit …, of geaccepteerd omdat …_\n",
    ]
    # Het pakket gaat naar een externe dienst: geen naam van de eigenaar erin.
    return "\n".join(delen).replace("Loes", "de eigenaar")


if __name__ == "__main__":
    doel = HOOFD / sys.argv[1]
    doel.parent.mkdir(exist_ok=True)
    doel.write_text(pakket(), encoding="utf-8", newline="\n")
    print(f"Geschreven: {doel} ({doel.stat().st_size // 1024} kB)")  # noqa: T201
