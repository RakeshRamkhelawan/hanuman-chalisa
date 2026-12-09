"""Mailwachtrij (E7 §7): klaarzetten, versturen, opnieuw proberen, opgeven en opruimen."""

import logging
import re
import smtplib
from datetime import timedelta
from pathlib import Path

import pytest
from django.core import mail as postvak
from django.core.mail import EmailMultiAlternatives
from django.core.management import call_command
from django.utils import timezone

from meldingen.mail import ONDERWERPEN, VELDEN, kleuren, zet_klaar
from meldingen.models import Uitgaand

pytestmark = pytest.mark.django_db
SJABLONEN = Path(__file__).resolve().parents[1] / "templates" / "mail"
ADRES = "student@voorbeeld.test"


def verstuur() -> None:
    call_command("verstuur_mail")


def onbereikbaar(monkeypatch) -> None:
    def weigert(self, *args: object, **kwargs: object) -> int:
        raise smtplib.SMTPServerDisconnected("weg")

    monkeypatch.setattr(EmailMultiAlternatives, "send", weigert)


@pytest.mark.eis("FR-MAIL-02")
def test_mail_heeft_platte_tekst_en_html_in_de_huisstijl():
    uitgaand = zet_klaar(ADRES, "proef")
    assert uitgaand.onderwerp == "Proefmail van hanumanchalisa.nl"
    assert "proefmail" in uitgaand.tekst and "<" not in uitgaand.tekst
    assert "<html" in uitgaand.html and kleuren()["saffraan_diep"] in uitgaand.html
    verstuur()
    bericht = postvak.outbox[0]
    assert bericht.from_email == "Hanuman Chalisa <info@hanumanchalisa.nl>"
    assert bericht.to == [ADRES] and bericht.alternatives[0].mimetype == "text/html"


@pytest.mark.eis("FR-MAIL-03")
def test_mail_weigert_een_veld_dat_niet_mag():
    with pytest.raises(ValueError, match="FR-MAIL-03"):
        zet_klaar(ADRES, "proef", reflectie="Wat ik voelde bij vers 19")
    assert not Uitgaand.objects.exists()


@pytest.mark.eis("FR-MAIL-01", "FR-MAIL-02", "FR-MAIL-03")
def test_elk_sjabloon_heeft_twee_versies_en_alleen_toegestane_velden():
    for sjabloon in ONDERWERPEN:
        assert (SJABLONEN / f"{sjabloon}.txt").exists() and (
            SJABLONEN / f"{sjabloon}.html"
        ).exists()
    for pad in SJABLONEN.iterdir():
        velden = {v.split(".")[0] for v in re.findall(r"{{\s*([\w.]+)", pad.read_text("utf-8"))}
        assert velden <= VELDEN | {"kleur"}, pad.name


@pytest.mark.eis("FR-MAIL-04")
def test_verstuurde_mail_wordt_gewist():
    zet_klaar(ADRES, "proef")
    verstuur()
    uitgaand = Uitgaand.objects.get()
    assert uitgaand.verstuurd_op and uitgaand.pogingen == 1
    assert (uitgaand.tekst, uitgaand.html) == ("", "")
    verstuur()
    assert len(postvak.outbox) == 1


@pytest.mark.eis("FR-MAIL-04", "NFR-BES-04")
def test_onbereikbare_mailserver_later_alsnog_verstuurd(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    settings.EMAIL_HOST, settings.EMAIL_PORT, settings.EMAIL_TIMEOUT = "127.0.0.1", 1, 2
    zet_klaar(ADRES, "proef")
    verstuur()  # poort 1 is dicht: de taak zelf loopt gewoon door
    uitgaand = Uitgaand.objects.get()
    assert uitgaand.pogingen == 1 and uitgaand.verstuurd_op is None and uitgaand.tekst
    assert uitgaand.volgende_poging > timezone.now() + timedelta(seconds=50)
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    verstuur()  # nog niet aan de beurt
    assert postvak.outbox == []
    Uitgaand.objects.update(volgende_poging=timezone.now())
    verstuur()
    assert len(postvak.outbox) == 1 and Uitgaand.objects.get().pogingen == 2


@pytest.mark.eis("FR-MAIL-04", "NFR-PRV-02")
def test_na_vijf_pogingen_opgegeven_met_fout_in_het_logboek(monkeypatch, caplog):
    onbereikbaar(monkeypatch)
    zet_klaar(ADRES, "proef")
    for _ in range(5):
        Uitgaand.objects.update(volgende_poging=timezone.now())
        verstuur()
    uitgaand = Uitgaand.objects.get()
    assert uitgaand.pogingen == 5 and uitgaand.opgegeven_op and uitgaand.tekst == ""
    fouten = [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR]
    assert fouten == [f"mail {uitgaand.pk} (proef) opgegeven na 5 pogingen: SMTPServerDisconnected"]
    assert ADRES not in caplog.text
    Uitgaand.objects.update(volgende_poging=timezone.now())
    verstuur()
    assert Uitgaand.objects.get().pogingen == 5


def test_wachttijd_loopt_op(monkeypatch):
    onbereikbaar(monkeypatch)
    zet_klaar(ADRES, "proef")
    wachttijden = []
    for _ in range(4):
        Uitgaand.objects.update(volgende_poging=timezone.now())
        voor = timezone.now()
        verstuur()
        wachttijden.append(
            round((Uitgaand.objects.get().volgende_poging - voor).total_seconds() / 60)
        )
    assert wachttijden == [1, 5, 30, 120]


def test_oude_verstuurde_mails_worden_opgeruimd():
    zet_klaar(ADRES, "proef")
    verstuur()
    wacht = zet_klaar(ADRES, "proef")
    oud = timezone.now() - timedelta(days=31)
    Uitgaand.objects.update(gewijzigd=oud, volgende_poging=timezone.now() + timedelta(hours=1))
    verstuur()
    assert list(Uitgaand.objects.values_list("pk", flat=True)) == [wacht.pk]


@pytest.mark.eis("FR-MAIL-04")
def test_plafond_per_uur_tegen_een_mailbom(settings, caplog):
    """#153 (review #55, H1): boven het plafond wacht de rest; de bewaking ziet de ERROR."""
    settings.MAIL_PER_UUR = 2
    for _ in range(3):
        zet_klaar(ADRES, "proef")
    verstuur()
    assert len(postvak.outbox) == 2
    assert [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR] == [
        "mailplafond van 2 per uur bereikt"
    ]
    verstuur()
    assert len(postvak.outbox) == 2
    Uitgaand.objects.exclude(verstuurd_op=None).update(
        verstuurd_op=timezone.now() - timedelta(minutes=61)
    )
    verstuur()
    assert len(postvak.outbox) == 3
