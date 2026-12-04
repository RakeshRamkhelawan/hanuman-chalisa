# Lokale controles (P03, ADR 0011). Rood = niet pushen.
# Vereist: .venv met requirements*.txt, Gitleaks, en de lokale database (README, "Lokaal draaien").

ifeq ($(OS),Windows_NT)
PY ?= .venv\Scripts\python.exe
else
PY ?= .venv/bin/python
endif

.PHONY: check test eisen opmaak foutpatronen typen templates vertaling deploy migraties dekking \
	toegankelijkheid bandit lekken licenties geheimen

check: opmaak foutpatronen typen templates vertaling deploy migraties dekking toegankelijkheid bandit lekken licenties geheimen
	@echo make check: alles groen

test:
	$(PY) -m pytest

# E6: tests die falen staan rood in het overzicht, dus het overzicht wordt ook dan gemaakt.
eisen:
	-$(PY) -m pytest -q --eisen-rapport=.eisen.json
	$(PY) scripts/eisen.py .eisen.json

opmaak:  # KWA-01
	$(PY) -m ruff format --check .

foutpatronen:  # KWA-02, KWA-04
	$(PY) -m ruff check .

typen:  # KWA-03
	$(PY) -m mypy app scripts conftest.py

TEMPLATEBESTANDEN = $(shell $(PY) -c "import pathlib; print(len(list(pathlib.Path('app').rglob('*.html'))))")

templates:  # KWA-06; djLint stopt met een fout als er nog geen enkele template is
ifeq ($(TEMPLATEBESTANDEN),0)
	@echo templates: nog geen templates
else
	$(PY) -m djlint app --lint
	$(PY) -m djlint app --check
endif

vertaling:  # KWA-13
	$(PY) scripts/vertaalcontrole.py

# KWA-11: productie-instellingen met verzonnen waarden; de sleutel wordt per keer willekeurig gemaakt.
deploy: export DJANGO_SETTINGS_MODULE = config.settings.prod
deploy: export DJANGO_SECRET_KEY = $(shell $(PY) -c "import secrets; print(secrets.token_urlsafe(50))")
deploy: export DJANGO_ALLOWED_HOSTS = hanumanchalisa.nl
deploy: export DJANGO_CSRF_TRUSTED_ORIGINS = https://hanumanchalisa.nl
deploy: export DATABASE_URL = postgres://controle@127.0.0.1:5432/controle
deploy:
	$(PY) app/manage.py check --deploy --fail-level WARNING

migraties:  # KWA-11
	$(PY) app/manage.py makemigrations --check --dry-run

dekking:  # KWA-07, KWA-14: alle tests behalve de browsertests, met de dekkingsgrens uit pyproject.toml
	$(PY) -m pytest --cov --cov-report=term -m "not browser"

toegankelijkheid:  # P17, NFR-GBR-03: axe-core, focus, beweging en externe bronnen in Chromium
	$(PY) -m pytest -m browser -q

bandit:  # KWA-08: geen bevindingen van niveau middel of hoog
	$(PY) -m bandit -c pyproject.toml -r app scripts conftest.py -ll -q

lekken:  # KWA-09: alles is vastgezet met hashes, dus pip is niet nodig om af te leiden
	$(PY) -m pip_audit --disable-pip --strict -r requirements.txt -r requirements-dev.txt

PRODUCTIE = $(shell $(PY) -c "import re; print(' '.join(re.findall(r'^([A-Za-z0-9_.-]+)==', open('requirements.txt').read(), re.M)))")
TOEGESTAAN = MIT;BSD;Apache;PSF;Python Software Foundation;ISC;MPL;Mozilla Public License;LGPL;Unlicense

licenties:  # KWA-12, NFR-ONH-05: alleen de bibliotheken van de app (E7 §3)
	$(PY) -m piplicenses --packages $(PRODUCTIE) --partial-match --allow-only="$(TOEGESTAAN)"

geheimen:  # KWA-10: geschiedenis en werkmap
	gitleaks git --config .gitleaks.toml --redact --no-banner .
	gitleaks dir --config .gitleaks.toml --redact --no-banner .
