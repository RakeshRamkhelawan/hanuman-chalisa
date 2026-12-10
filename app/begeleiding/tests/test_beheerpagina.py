"""Beheerpagina (#166, ADR 0041): uitnodigen, gegevens wijzigen, leraar laten stoppen en
verwijderen; alleen voor de beheerder (fixture `leraar` is Loes, beheerder)."""

import re
import secrets
from datetime import timedelta

import pytest
from django.test import Client
from django.utils import timezone

from accounts.models import Gebruiker, Uitnodiging
from accounts.tests.test_inloggen import inloggen
from begeleiding.tests.test_begeleiding import _leraar
from kern.models import Beveiligingslog
from meldingen.models import Uitgaand

BEHEER = "/leraar/beheer/"
WERKT_NIET = "Deze link werkt niet meer"


def _beheer(gebruiker: Gebruiker) -> str:
    return f"{BEHEER}{gebruiker.kenmerk}/"


def _nodig_uit(client: Client, email: str, rol: str = "student", begeleider: str = ""):
    gegevens = {"naam": "Anjana", "email": email, "rol": rol, "begeleider": begeleider}
    return client.post(BEHEER, gegevens)


def _link(email: str) -> str:
    tekst = Uitgaand.objects.filter(sjabloon="uitnodiging", aan=email).latest("pk").tekst
    return re.search(r"https?://[^/\s]+(/\S+)", tekst).group(1)


def _afmaken(adres: str, wachtwoord: str, **anders):
    gegevens = {
        "wachtwoord": wachtwoord,
        "herkomst": "tempel",
        "leeftijd": "on",
        "toestemming": "on",
        **anders,
    }
    return Client().post(adres, gegevens)


@pytest.mark.eis("FR-LER-09", "SEC-TOE-02")
def test_alleen_de_beheerder_komt_op_de_beheerpagina(client, client_a, client_leraar, student_a):
    _rama, client_rama = _leraar("rama@voorbeeld.test", "Rama")
    adressen = [BEHEER, _beheer(student_a), _beheer(student_a) + "verwijderen/"]
    for ander in (client, client_a, client_rama):
        for adres in adressen:
            assert ander.get(adres).status_code == 404, adres
            assert ander.post(adres, {"actie": "gegevens"}).status_code == 404, adres
    assert Gebruiker.objects.filter(pk=student_a.pk).exists()
    assert client_leraar.get(BEHEER).status_code == 200
    assert Beveiligingslog.objects.filter(gebeurtenis="toegang_geweigerd").exists()


@pytest.mark.eis("FR-LER-09", "FR-ACC-02", "FR-ACC-03", "SEC-AUT-06", "FR-MAIL-03")
def test_student_uitnodigen_en_zelf_het_account_afmaken(client_leraar, leraar):
    rama, _client = _leraar("rama@voorbeeld.test", "Rama")
    antwoord = _nodig_uit(client_leraar, "Anjana@Voorbeeld.test", begeleider=str(rama.pk))
    assert antwoord["Location"] == f"{BEHEER}?uitgenodigd#uitnodigingen"
    assert not Gebruiker.objects.filter(email="anjana@voorbeeld.test").exists()  # nog geen account
    assert not Uitgaand.objects.filter(sjabloon="leraar_uitgenodigd").exists()  # alleen bij leraar
    adres = _link("anjana@voorbeeld.test")
    assert "Account afmaken" in Client().get(adres).content.decode()  # openen gebruikt niets op
    wachtwoord = secrets.token_urlsafe(16)
    zonder = _afmaken(adres, wachtwoord, toestemming="")
    assert zonder.status_code == 200 and "Zonder dit vinkje" in zonder.content.decode()
    assert not Gebruiker.objects.filter(email="anjana@voorbeeld.test").exists()
    assert _afmaken(adres, wachtwoord)["Location"] == "/inloggen/?bevestigd"
    nieuw = Gebruiker.objects.get(email="anjana@voorbeeld.test")
    assert (nieuw.rol, nieuw.begeleider, nieuw.naam) == ("student", rama, "Anjana")
    assert nieuw.email_bevestigd and nieuw.toestemming_op and nieuw.leeftijd_bevestigd
    assert not Uitnodiging.objects.exists()
    assert WERKT_NIET in Client().get(adres).content.decode()  # eenmalig
    assert inloggen(Client(), "anjana@voorbeeld.test", wachtwoord)["Location"] == "/pad/"


@pytest.mark.eis("FR-LER-09", "FR-ACC-10", "SEC-AUT-09")
def test_leraar_uitnodigen_mailt_de_beheerder_en_vraagt_16_tekens(client_leraar, leraar):
    _nodig_uit(client_leraar, "bharata@voorbeeld.test", rol="leraar")
    melding = Uitgaand.objects.get(sjabloon="leraar_uitgenodigd")
    assert melding.aan == leraar.email
    adres = _link("bharata@voorbeeld.test")
    kort = _afmaken(adres, secrets.token_urlsafe(9))  # 12 tekens: genoeg voor een student
    assert "Voor het leraarsaccount is dit wachtwoord te kort" in kort.content.decode()
    _afmaken(adres, secrets.token_urlsafe(16))
    assert Gebruiker.objects.get(email="bharata@voorbeeld.test").rol == "leraar"
    # Een beheerder kan niet worden uitgenodigd; die rol blijft op de server.
    assert _nodig_uit(client_leraar, "x@voorbeeld.test", rol="beheerder").status_code == 400
    assert not Uitnodiging.objects.filter(email="x@voorbeeld.test").exists()


@pytest.mark.eis("FR-LER-09")
def test_geen_uitnodiging_voor_een_bestaand_adres(client_leraar, student_a):
    antwoord = _nodig_uit(client_leraar, student_a.email.upper())
    assert antwoord.status_code == 400
    assert "Er is al een account met dit e-mailadres." in antwoord.content.decode()
    _nodig_uit(client_leraar, "anjana@voorbeeld.test")
    assert _nodig_uit(client_leraar, "anjana@voorbeeld.test").status_code == 400
    assert Uitnodiging.objects.count() == 1


@pytest.mark.eis("FR-LER-10", "SEC-AUT-06")
def test_opnieuw_sturen_intrekken_en_verlopen(client_leraar):
    _nodig_uit(client_leraar, "anjana@voorbeeld.test")
    eerste = _link("anjana@voorbeeld.test")
    uitnodiging = Uitnodiging.objects.get()
    assert client_leraar.post(f"{BEHEER}uitnodiging/{uitnodiging.pk}/opnieuw/").status_code == 302
    tweede = _link("anjana@voorbeeld.test")
    assert tweede != eerste
    assert WERKT_NIET in Client().get(eerste).content.decode()
    Uitnodiging.objects.update(verloopt_op=timezone.now() - timedelta(seconds=1))
    assert WERKT_NIET in Client().get(tweede).content.decode()
    assert client_leraar.post(f"{BEHEER}uitnodiging/{uitnodiging.pk}/intrekken/").status_code == 302
    assert not Uitnodiging.objects.exists()
    soorten = set(Beveiligingslog.objects.values_list("gebeurtenis", flat=True))
    assert {"uitnodiging_verstuurd", "uitnodiging_ingetrokken"} <= soorten


@pytest.mark.eis("FR-LER-10", "FR-ACC-07")
def test_naam_meteen_en_email_pas_na_de_link(client_leraar, student_a):
    gegevens = {"actie": "gegevens", "naam": "Sita Devi", "email": "nieuw@voorbeeld.test"}
    antwoord = client_leraar.post(_beheer(student_a), gegevens)
    assert antwoord["Location"] == _beheer(student_a) + "?opgeslagen"
    student_a.refresh_from_db()
    assert student_a.naam == "Sita Devi"
    assert student_a.email != "nieuw@voorbeeld.test"  # pas na de link in de mail
    assert Uitgaand.objects.filter(sjabloon="email_wijzigen", aan="nieuw@voorbeeld.test").exists()
    assert Uitgaand.objects.filter(sjabloon="email_wijziging_gemeld", aan=student_a.email).exists()


@pytest.mark.eis("FR-LER-11", "FR-LER-07", "SEC-SES-02")
def test_leraar_laten_stoppen_verplaatst_de_studenten(client_leraar, student_a):
    rama, client_rama = _leraar("rama@voorbeeld.test", "Rama")
    lakshmana, _client = _leraar("lakshmana@voorbeeld.test", "Lakshmana")
    Gebruiker.objects.filter(pk=student_a.pk).update(begeleider=rama)
    assert client_rama.get("/leraar/").status_code == 200
    gegevens = {"actie": "stoppen", "begeleider": str(lakshmana.pk)}
    assert client_leraar.post(_beheer(rama), gegevens)["Location"] == _beheer(rama) + "?gestopt"
    rama.refresh_from_db()
    student_a.refresh_from_db()
    assert rama.rol == "student" and student_a.begeleider == lakshmana
    assert client_rama.get("/leraar/").status_code != 200  # de sessie van Rama is vervallen
    assert Beveiligingslog.objects.filter(
        gebeurtenis="rol_gewijzigd", gebruiker_id=rama.pk
    ).exists()


@pytest.mark.eis("FR-LER-12", "FR-PRV-02")
def test_account_verwijderen_na_bevestiging(client_leraar, student_a):
    rama, _client = _leraar("rama@voorbeeld.test", "Rama")
    Gebruiker.objects.filter(pk=student_a.pk).update(begeleider=rama)
    bevestigen = client_leraar.get(_beheer(rama) + "verwijderen/").content.decode()
    assert "De 1 student van deze leraar gaat naar jou." in bevestigen
    assert Gebruiker.objects.filter(pk=rama.pk).exists()  # alleen de vraag
    antwoord = client_leraar.post(_beheer(rama) + "verwijderen/")
    assert antwoord["Location"] == f"{BEHEER}?verwijderd"
    assert not Gebruiker.objects.filter(pk=rama.pk).exists()
    student_a.refresh_from_db()
    assert student_a.begeleider is None  # valt onder de beheerder


@pytest.mark.eis("FR-ACC-10", "FR-LER-12")
def test_de_beheerder_zelf_is_hier_niet_te_regelen(client_leraar, leraar):
    assert client_leraar.get(_beheer(leraar)).status_code == 404
    assert client_leraar.post(_beheer(leraar) + "verwijderen/").status_code == 404
    assert Gebruiker.objects.filter(pk=leraar.pk, rol="beheerder").exists()
