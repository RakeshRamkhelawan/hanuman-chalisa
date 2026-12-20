"""De site als app op het beginscherm (#180): manifest, iconen en de uitleg op Mijn account."""

import json
import os
import re
import struct
from pathlib import Path

import pytest

from accounts.tests.test_inloggen import maak
from kern.tests.scenario import browserfouten, log_in

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")  # Playwright heeft een eigen event-loop

__all__ = ["browserfouten"]  # fixture uit scenario.py

STATIC = Path(__file__).resolve().parents[2] / "static"
MANIFEST = json.loads((STATIC / "app/manifest.json").read_text(encoding="utf-8"))


def _maat(png: Path) -> str:
    kop = png.read_bytes()[:24]
    assert kop[:8] == b"\x89PNG\r\n\x1a\n", png
    breedte, hoogte = struct.unpack(">II", kop[16:24])
    return f"{breedte}x{hoogte}"


@pytest.mark.eis("NFR-GBR-01")
def test_manifest_opent_de_site_schermvullend_vanaf_het_begin():
    assert MANIFEST["name"] == "Hanuman Chalisa" and MANIFEST["lang"] == "nl"
    assert MANIFEST["start_url"] == "/" and MANIFEST["scope"] == "/"
    assert MANIFEST["display"] == "standalone"


def test_iconen_bestaan_in_de_opgegeven_maat_ook_voor_android_en_iphone():
    for icoon in MANIFEST["icons"]:
        assert _maat(STATIC / "app" / icoon["src"]) == icoon["sizes"]
    doelen = {i["purpose"] for i in MANIFEST["icons"]}
    assert {"any", "maskable"} <= doelen
    assert {"192x192", "512x512"} <= {i["sizes"] for i in MANIFEST["icons"]}
    assert _maat(STATIC / "app/apple-touch-icon.png") == "180x180"


def test_kleuren_van_het_manifest_komen_uit_de_tokens():
    tokens = (STATIC / "css/tokens.css").read_text(encoding="utf-8")
    assert re.search(rf"--kleur-saffraan-diep:\s*{MANIFEST['theme_color']};", tokens)
    assert re.search(rf"--kleur-creme:\s*{MANIFEST['background_color']};", tokens)


@pytest.mark.django_db
def test_elke_pagina_verwijst_naar_het_manifest_en_het_icoon(client):
    html = client.get("/").content.decode()
    assert 'rel="manifest"' in html and 'crossorigin="use-credentials"' in html
    assert 'rel="apple-touch-icon"' in html and 'name="theme-color"' in html


@pytest.mark.browser
@pytest.mark.django_db(transaction=True)
@pytest.mark.eis("NFR-GBR-01")
def test_vanaf_het_leerpad_naar_de_uitleg_en_manifest_en_iconen_laden(
    page, live_server, browserfouten
):
    maak()
    log_in(page, live_server.url, "student@voorbeeld.test")
    page.wait_for_url(f"{live_server.url}/pad/")
    page.click(".navigatie >> text=Account")
    page.wait_for_url(f"{live_server.url}/account/")
    uitleg = page.inner_text("#app")
    assert "App op je telefoon" in uitleg and "Zet op beginscherm" in uitleg
    assert "drie puntjes rechtsonder" in uitleg  # iOS 26: Deel zit soms daarachter (#202)
    # Zoals de telefoon het doet: het manifest ophalen en elk icoon ten opzichte daarvan.
    geladen = page.evaluate(
        """async () => {
          const adres = document.querySelector('link[rel=manifest]').href;
          const manifest = await (await fetch(adres, {credentials: 'include'})).json();
          const iconen = await Promise.all(manifest.icons.map(
            async (i) => (await fetch(new URL(i.src, adres))).status));
          return {naam: manifest.name, iconen};
        }"""
    )
    assert geladen == {"naam": "Hanuman Chalisa", "iconen": [200, 200, 200]}
    # Chromium zelf: wat staat installeren als app in de weg?
    cdp = page.context.new_cdp_session(page)
    bezwaren = cdp.send("Page.getInstallabilityErrors")["installabilityErrors"]
    assert [b["errorId"] for b in bezwaren] == []
    assert browserfouten == []
