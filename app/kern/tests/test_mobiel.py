"""Op de telefoon (#177, E8): elk tikdoel minstens 44 × 44 px en niets breder dan het scherm,
op 320 en 390 pixels breed. Een link midden in lopende tekst telt niet mee (WCAG 2.5.8)."""

import os

import pytest
from django_otp.plugins.otp_totp.models import TOTPDevice

from accounts.models import Gebruiker
from accounts.tests.test_inloggen import maak
from begeleiding.models import Opdracht
from feedback.models import Feedback
from kern.tests.scenario import log_in, log_in_met_code, schone_limieten
from leerpad.tests.hulp import maak_vers
from reflecties.models import Reflectie

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")  # Playwright heeft een eigen event-loop

pytestmark = [pytest.mark.browser, pytest.mark.django_db(transaction=True)]
__all__ = ["schone_limieten"]  # fixture uit scenario.py

KNELPUNTEN = """() => {
  const uit = [];
  const zicht = (e) => {
    const r = e.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && !e.closest("[aria-hidden=true]");
  };
  const naam = (e) => `${e.tagName.toLowerCase()} "${(e.innerText || "").trim().slice(0, 30)}"`;
  for (const e of document.querySelectorAll("a[href],button,select,textarea,input,summary")) {
    if (!zicht(e) || e.matches("input[type=hidden]")) continue;
    let r = e.getBoundingClientRect();
    if (e.matches("input[type=checkbox],input[type=radio]")) {
      const label = e.closest("label") || document.querySelector(`label[for="${e.id}"]`);
      if (label) r = label.getBoundingClientRect();
      if (r.height < 44) uit.push(`tikdoel ${naam(label || e)} ${Math.round(r.height)} hoog`);
      continue;
    }
    const inTekst = e.tagName === "A" && getComputedStyle(e).display === "inline"
      && e.closest("p,li,dd");
    if (!inTekst && (r.height < 44 || r.width < 44)) {
      uit.push(`tikdoel ${naam(e)} ${Math.round(r.width)}x${Math.round(r.height)}`);
    }
  }
  for (const e of document.querySelectorAll("main *")) {
    if (zicht(e) && e.getBoundingClientRect().right > window.innerWidth + 1) {
      uit.push(`breder dan het scherm: ${naam(e)}`);
    }
  }
  return uit;
}"""


def _knelpunten(page, basis: str, paden: list[str]) -> list[str]:
    gevonden = []
    for pad in paden:
        page.goto(f"{basis}{pad}", wait_until="networkidle")
        for breedte in (320, 390):
            page.set_viewport_size({"width": breedte, "height": 800})
            gevonden += [f"{pad} @{breedte}: {k}" for k in page.evaluate(KNELPUNTEN)]
    return gevonden


@pytest.mark.eis("NFR-GBR-02")
def test_openbare_schermen_en_studentschermen_passen_op_de_telefoon(page, live_server):
    student = maak()
    vers = maak_vers("D1", 1, 1)
    Reflectie.objects.create(gebruiker=student, vers=vers, tekst="Kracht is rustig blijven.")
    Opdracht.objects.create(
        student=student, vers=vers, toelichting="Zing dit vers.", streefdatum="2026-12-20"
    )
    gevonden = _knelpunten(page, live_server.url, ["/", "/aanmelden/", "/inloggen/"])
    log_in(page, live_server.url, "student@voorbeeld.test")
    page.wait_for_url(f"{live_server.url}/pad/")
    gevonden += _knelpunten(
        page,
        live_server.url,
        ["/pad/", "/vers/D1/", "/reflecties/", "/berichten/", "/account/", "/account/gegevens/"],
    )
    assert gevonden == []


@pytest.mark.eis("NFR-GBR-02")
def test_leraarsschermen_passen_op_de_telefoon(page, live_server):
    beheerder = maak("meera@voorbeeld.test", rol="beheerder")
    student = maak()
    Gebruiker.objects.filter(pk=student.pk).update(begeleider=beheerder)
    Feedback.objects.create(gebruiker=student, tekst="De uitspraak is lastig.")
    apparaat = TOTPDevice.objects.create(user=beheerder, name="telefoon", confirmed=True)
    log_in_met_code(page, live_server.url, apparaat)
    page.wait_for_url(lambda adres: "/inloggen/" not in adres)
    gevonden = _knelpunten(
        page,
        live_server.url,
        [
            "/leraar/dashboard/",
            "/leraar/",
            f"/leraar/student/{student.kenmerk}/",
            "/leraar/aanmeldingen/",
            "/leraar/feedback/",
            "/leraar/kennis/",
            "/leraar/beheer/",
        ],
    )
    assert gevonden == []
