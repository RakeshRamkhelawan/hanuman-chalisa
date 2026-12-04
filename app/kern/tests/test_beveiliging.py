import importlib
import re
import sys
from pathlib import Path

import pytest
from django.test import Client

TEMPLATES = Path(__file__).resolve().parents[2] / "templates"

# Elke pagina telt mee in de snelheidslimiet, en die staat in de databasecache.
pytestmark = pytest.mark.django_db


@pytest.mark.eis("SEC-HDR-02")
def test_csp_alleen_eigen_site_zonder_inline(client):
    csp = client.get("/voorbeeld")["Content-Security-Policy"]
    regels = dict(r.strip().split(" ", 1) for r in csp.split(";"))
    assert regels["default-src"] == "'self'"
    assert regels["script-src"] == "'self'"
    assert regels["style-src"] == "'self'"
    assert regels["frame-ancestors"] == "'none'"
    assert regels["form-action"] == "'self'"
    assert regels["base-uri"] == "'none'"
    assert "unsafe" not in csp


@pytest.mark.eis("SEC-HDR-03")
def test_overige_beveiligingsheaders(client):
    antwoord = client.get("/voorbeeld")
    assert antwoord["X-Content-Type-Options"] == "nosniff"
    assert antwoord["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert antwoord["Cross-Origin-Opener-Policy"] == "same-origin"
    assert antwoord["X-Frame-Options"] == "DENY"
    assert antwoord["Permissions-Policy"] == "camera=(), microphone=(), geolocation=()"


@pytest.mark.eis("SEC-HDR-04")
def test_verzoek_zonder_csrf_token_wordt_geweigerd():
    assert Client(enforce_csrf_checks=True).post("/voorbeeld").status_code == 403


@pytest.mark.eis("SEC-HDR-02")
def test_templates_zonder_inline_scripts_of_stijlen():
    inline = re.compile(r"<script(?![^>]*\bsrc=)[^>]*>|<style\b|\sstyle=|\son[a-z]+=", re.I)
    fouten = [p.name for p in TEMPLATES.rglob("*.html") if inline.search(p.read_text("utf-8"))]
    assert fouten == []


@pytest.mark.eis("SEC-HDR-01", "KWA-11")
def test_productie_alleen_https_met_lange_hsts(monkeypatch):
    monkeypatch.setenv("DJANGO_SECRET_KEY", "verzonnen-sleutel-voor-deze-test")
    monkeypatch.setenv("DJANGO_ALLOWED_HOSTS", "hanumanchalisa.nl")
    monkeypatch.setenv("DJANGO_CSRF_TRUSTED_ORIGINS", "https://hanumanchalisa.nl")
    monkeypatch.setenv("DATABASE_URL", "postgres://controle@127.0.0.1:5432/controle")
    monkeypatch.delitem(sys.modules, "config.settings.prod", raising=False)
    prod = importlib.import_module("config.settings.prod")
    assert prod.DEBUG is False
    assert prod.SECURE_SSL_REDIRECT is True
    assert prod.SECURE_HSTS_SECONDS >= 31_536_000
    assert prod.SECURE_HSTS_INCLUDE_SUBDOMAINS is True
    assert prod.SESSION_COOKIE_SECURE is True
    assert prod.CSRF_COOKIE_SECURE is True
    assert prod.SESSION_COOKIE_HTTPONLY is True
    assert prod.SESSION_COOKIE_SAMESITE == "Lax"
