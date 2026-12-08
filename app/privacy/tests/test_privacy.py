"""Privacyfuncties (#51): FR-PRV-01/02/03/05, NFR-PRV-05.

Student A (Sita) downloadt en verwijdert; student B (Urmila) mag daar niets van merken.
"""

import json
from datetime import timedelta

import pytest
from django.apps import apps
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.db.models import ForeignKey
from django.utils import timezone

from accounts.models import Gebruiker
from accounts.tests.test_inloggen import FOUT, WACHTWOORD, maak
from begeleiding.models import Notitie
from feedback.models import Feedback
from gids.models import Bericht, Gesprek
from kern.models import Beveiligingslog
from leerpad.models import Voortgang
from leerpad.tests.hulp import kort, maak_vers
from meldingen.mail import zet_klaar
from meldingen.models import Uitgaand
from privacy.gegevens import NIET_IN_DOWNLOAD, _onderdelen, verwijder
from privacy.models import Verwijderd
from reciteren.models import Logregel
from reflecties.models import Reflectie

pytestmark = pytest.mark.django_db

VAN_A = "Wat Hanuman voor mij betekent"
VAN_B = "Dit is van Urmila alleen"


def _vul(student: Gebruiker, tekst: str, nummer: int) -> None:
    """Een rij in de tabellen waar een student het meest in schrijft, en een mail in de wachtrij."""
    vers = maak_vers(f"V{nummer}", nummer, 1)
    Reflectie.objects.create(gebruiker=student, vers=vers, tekst=tekst)
    Notitie.objects.create(student=student, tekst=f"Notitie: {tekst}")
    gesprek = Gesprek.objects.create(gebruiker=student, vers=vers)
    Bericht.objects.create(gesprek=gesprek, rol="student", tekst=tekst)
    Feedback.objects.create(gebruiker=student, vers=vers, tekst=tekst)
    Logregel.objects.create(gebruiker=student, datum=timezone.localdate(), aantal=3)
    Voortgang.objects.create(gebruiker=student, vers=vers, soort="klank")
    zet_klaar(student.email, "proef", naam=student.naam)


def _verwijzingen() -> list[tuple[type, str]]:
    """Elk veld in de app dat naar een gebruiker verwijst, behalve de begeleider zelf."""
    return [
        (model, veld.name)
        for model in apps.get_models()
        for veld in model._meta.get_fields()
        if isinstance(veld, ForeignKey) and veld.related_model is Gebruiker
        and model is not Gebruiker
    ]  # fmt: skip


@pytest.mark.eis("FR-PRV-01")
def test_download_bevat_alles_van_mij_en_niets_van_een_ander(client_a, student_a, student_b):
    _vul(student_a, VAN_A, 1)
    _vul(student_b, VAN_B, 2)
    antwoord = client_a.get("/account/gegevens/downloaden/")
    assert "attachment" in antwoord["Content-Disposition"]
    inhoud = antwoord.content.decode()
    gegevens = json.loads(inhoud)
    assert set(gegevens) == {"account"} | {naam for naam, _, _ in _onderdelen(student_a)}
    assert gegevens["account"]["email"] == student_a.email
    assert gegevens["reflecties"][0]["tekst"] == VAN_A
    assert gegevens["gesprekken met de gids"][0]["tekst"] == VAN_A
    assert gegevens["notities van je leraar"][0]["tekst"] == f"Notitie: {VAN_A}"  # #148
    assert VAN_B not in inhoud and student_b.email not in inhoud
    assert student_a.password not in inhoud  # de hash van het wachtwoord gaat nooit mee
    overzicht = kort(client_a.get("/account/gegevens/"))
    assert VAN_A in overzicht and VAN_B not in overzicht


@pytest.mark.eis("FR-PRV-01")
def test_elke_tabel_met_een_gebruiker_staat_in_de_download_of_heeft_een_reden(student_a):
    gedekt = {rijen.model._meta.label for _, rijen, _ in _onderdelen(student_a)}
    gemist = {model._meta.label for model, _ in _verwijzingen()} - gedekt - set(NIET_IN_DOWNLOAD)
    assert not gemist, f"zet deze tabel in _onderdelen of NIET_IN_DOWNLOAD: {gemist}"


@pytest.mark.eis("FR-PRV-02", "FR-PRV-05", "NFR-PRV-05")
def test_verwijderen_laat_geen_rij_van_de_student_achter(client_a, student_a, student_b):
    _vul(student_a, VAN_A, 1)
    _vul(student_b, VAN_B, 2)
    pk, kenmerk, email = student_a.pk, student_a.kenmerk, student_a.email
    assert Beveiligingslog.objects.filter(gebruiker_id=pk).exists()  # het inloggen
    antwoord = client_a.post("/account/verwijderen/", {"wachtwoord": WACHTWOORD})
    assert "Je account en al je gegevens zijn verwijderd" in kort(antwoord)
    assert client_a.get("/pad/").status_code == 302  # uitgelogd
    assert not Gebruiker.objects.filter(pk=pk).exists()
    for model, veld in _verwijzingen():
        assert not model.objects.filter(**{f"{veld}_id": pk}).exists(), model._meta.label
    assert not Beveiligingslog.objects.filter(gebruiker_id=pk).exists()
    weg = Beveiligingslog.objects.get(gebeurtenis=Beveiligingslog.Soort.ACCOUNT_VERWIJDERD)
    assert weg.gebruiker_id is None
    assert not Uitgaand.objects.filter(aan__iexact=email).exists()
    for sessie in Session.objects.all():
        assert sessie.get_decoded().get("_auth_user_id") != str(pk)
    assert Verwijderd.objects.filter(kenmerk=kenmerk).exists()
    # Urmila merkt er niets van.
    assert Reflectie.objects.filter(gebruiker=student_b, tekst=VAN_B).exists()
    assert Uitgaand.objects.filter(aan=student_b.email).exists()


@pytest.mark.eis("FR-PRV-05")
def test_de_lijst_van_verwijderde_accounts_bevat_geen_persoonsgegevens():
    velden = {veld.name for veld in Verwijderd._meta.get_fields()}
    assert velden == {"id", "kenmerk", "verwijderd_op"}


@pytest.mark.eis("FR-PRV-02")
def test_verwijderen_vraagt_het_juiste_wachtwoord_en_remt_af(client_a, student_a):
    antwoord = client_a.post("/account/verwijderen/", {"wachtwoord": FOUT})
    assert antwoord.status_code == 200 and "Dit wachtwoord klopt niet." in kort(antwoord)
    assert Gebruiker.objects.filter(pk=student_a.pk).exists()
    for _ in range(4):
        client_a.post("/account/verwijderen/", {"wachtwoord": FOUT})
    # Na vijf fouten wacht ook het goede wachtwoord.
    antwoord = client_a.post("/account/verwijderen/", {"wachtwoord": WACHTWOORD})
    assert antwoord.status_code == 429
    assert Gebruiker.objects.filter(pk=student_a.pk).exists()


@pytest.mark.eis("FR-PRV-02")
def test_een_leraarsaccount_gaat_via_de_beheerder(client_leraar, leraar):
    assert "verwijdert de beheerder" in kort(client_leraar.get("/account/verwijderen/"))
    client_leraar.post("/account/verwijderen/", {"wachtwoord": WACHTWOORD})
    assert Gebruiker.objects.filter(pk=leraar.pk).exists()


def _inactief(gebruiker: Gebruiker, dagen: int) -> None:
    Gebruiker.objects.filter(pk=gebruiker.pk).update(
        last_login=timezone.now() - timedelta(days=dagen)
    )


@pytest.mark.eis("FR-PRV-03")
def test_inactief_na_een_jaar_een_mail_en_na_nog_een_maand_weg(student_a, student_b, leraar):
    _inactief(student_a, 366)
    _inactief(student_b, 300)
    _inactief(leraar, 800)
    call_command("inactieve_accounts")
    mail = Uitgaand.objects.get(sjabloon="inactief_waarschuwing")
    assert mail.aan == student_a.email and "/inloggen/" in mail.tekst
    call_command("inactieve_accounts")  # geen tweede mail
    assert Uitgaand.objects.filter(sjabloon="inactief_waarschuwing").count() == 1
    # Een maand later, nog steeds niet ingelogd.
    Gebruiker.objects.filter(pk=student_a.pk).update(
        inactief_gewaarschuwd_op=timezone.now() - timedelta(days=31)
    )
    call_command("inactieve_accounts")
    assert not Gebruiker.objects.filter(pk=student_a.pk).exists()
    assert Verwijderd.objects.filter(kenmerk=student_a.kenmerk).exists()
    assert Gebruiker.objects.filter(pk__in=[student_b.pk, leraar.pk]).count() == 2


@pytest.mark.eis("FR-PRV-03")
def test_wie_na_de_mail_inlogt_blijft(student_a):
    _inactief(student_a, 366)
    call_command("inactieve_accounts")
    Gebruiker.objects.filter(pk=student_a.pk).update(
        inactief_gewaarschuwd_op=timezone.now() - timedelta(days=31),
        last_login=timezone.now() - timedelta(days=2),
    )
    call_command("inactieve_accounts")
    student_a.refresh_from_db()
    assert student_a.inactief_gewaarschuwd_op is None


@pytest.mark.eis("FR-PRV-05")
def test_na_een_backupherstel_wordt_opnieuw_verwijderd(student_a, student_b):
    verwijder(maak("terug@voorbeeld.test"), reden="zelf")
    # Een teruggezette back-up brengt het account terug: zelfde kenmerk, nieuwe rij.
    terug = maak("terug@voorbeeld.test")
    Gebruiker.objects.filter(pk=terug.pk).update(kenmerk=Verwijderd.objects.get().kenmerk)
    call_command("verwijder_opnieuw")
    assert not Gebruiker.objects.filter(email="terug@voorbeeld.test").exists()
    assert Gebruiker.objects.filter(pk__in=[student_a.pk, student_b.pk]).count() == 2


@pytest.mark.eis("FR-PRV-01", "SEC-INV-02")
def test_download_is_nooit_als_html_te_lezen(client_a, student_a):
    """ZAP (#54): zelfs geopend in een browser kan tekst uit de download geen HTML worden."""
    _vul(student_a, "</p><script>alert(1)</script> & meer", 1)
    inhoud = client_a.get("/account/gegevens/downloaden/").content.decode()
    assert "<" not in inhoud and ">" not in inhoud
    reflectie = json.loads(inhoud)["reflecties"][0]["tekst"]
    assert reflectie == "</p><script>alert(1)</script> & meer"
