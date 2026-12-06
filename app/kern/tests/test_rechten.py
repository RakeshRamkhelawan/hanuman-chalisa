"""Rechtencontrole: alles dicht tenzij een regel de view opent (SEC-TOE-01/02/05, ADR 0007)."""

from datetime import timedelta

import pytest
from django.http import Http404, HttpResponse
from django.urls import URLPattern, URLResolver, get_resolver, include, path

from accounts.models import BekendApparaat, Gebruiker, Token
from kern.beheer import beheer
from kern.rechten import eigen_of_404, ingelogd, leraar, openbaar

pytestmark = pytest.mark.django_db
PROEF = pytest.mark.urls("kern.tests.test_rechten")


def zonder_regel(request):
    return HttpResponse("open")


@openbaar
def alleen_openbaar(request):
    return HttpResponse("open")


@ingelogd
def alleen_ingelogd(request):
    return HttpResponse("open")


@leraar
def alleen_leraar(request):
    return HttpResponse("open")


# Proefadressen voor @PROEF, naast alle echte (die zijn nodig voor de doorverwijzing naar inloggen).
urlpatterns = [
    path("proef/zonder/", zonder_regel),
    path("proef/openbaar/", alleen_openbaar),
    path("proef/ingelogd/", alleen_ingelogd),
    path("proef/leraar/", alleen_leraar),
    path("", include("config.urls")),
]


def _views(patronen, naamruimte=""):
    """(adres, view, naamruimte) van elk adres, ook in geneste includes."""
    for patroon in patronen:
        if isinstance(patroon, URLResolver):
            ruimte = patroon.namespace or naamruimte
            for adres, view, binnen in _views(patroon.url_patterns, ruimte):
                yield f"{patroon.pattern}{adres}", view, binnen
        else:
            assert isinstance(patroon, URLPattern)
            yield str(patroon.pattern), patroon.callback, naamruimte


@pytest.mark.eis("SEC-TOE-01")
def test_elke_view_heeft_een_regel_behalve_het_beheerscherm(beheer_pad):
    alle = list(_views(get_resolver().url_patterns))
    zonder = [
        adres
        for adres, view, ruimte in alle
        if ruimte != beheer.name and not hasattr(view, "regel")
    ]
    assert zonder == []
    assert any(ruimte == beheer.name for _, _, ruimte in alle)  # het beheerscherm telt mee
    regels = {adres: view.regel for adres, view, ruimte in alle if ruimte != beheer.name}
    assert regels["pad/"] == regels["account/tweestap/"] == "ingelogd"
    assert regels["inloggen/"] == regels["gezond"] == "openbaar"


@PROEF
@pytest.mark.eis("SEC-TOE-01")
def test_middleware_weigert_een_view_zonder_regel(client, client_leraar):
    assert client.get("/proef/zonder/").status_code == 404
    assert client.post("/proef/zonder/").status_code == 404  # 404, niet de 403 van CSRF
    assert client_leraar.get("/proef/zonder/").status_code == 404
    assert client.get("/proef/openbaar/").status_code == 200


@pytest.mark.eis("SEC-TOE-01", "SEC-TOE-04")
def test_beheerscherm_valt_buiten_de_middleware_en_houdt_eigen_controle(
    client_a, client_leraar, beheer_pad
):
    assert client_a.get(beheer_pad).status_code == 404
    assert client_leraar.get(beheer_pad)["Location"].startswith(f"{beheer_pad}bevestigen/")


@PROEF
@pytest.mark.eis("SEC-TOE-01")
def test_ingelogd(client, client_a, client_leraar):
    antwoord = client.get("/proef/ingelogd/?x=1")
    assert antwoord["Location"] == "/inloggen/?next=/proef/ingelogd/%3Fx%3D1"
    assert client_a.get("/proef/ingelogd/").status_code == 200
    assert client_leraar.get("/proef/ingelogd/").status_code == 200


@PROEF
@pytest.mark.eis("SEC-TOE-01")
def test_ingelogd_zonder_bevestigd_adres_wordt_uitgelogd(client_a, student_a):
    Gebruiker.objects.filter(pk=student_a.pk).update(email_bevestigd=None)
    assert client_a.get("/proef/ingelogd/")["Location"] == "/inloggen/"
    assert "_auth_user_id" not in client_a.session


@PROEF
@pytest.mark.eis("SEC-TOE-01")
def test_student_tegen_leraar(client, client_a, client_leraar, leraar):
    assert client.get("/proef/leraar/").status_code == 404
    assert client_a.get("/proef/leraar/").status_code == 404
    assert client_leraar.get("/proef/leraar/").status_code == 200
    Gebruiker.objects.filter(pk=leraar.pk).update(email_bevestigd=None)
    assert client_leraar.get("/proef/leraar/").status_code == 404


@pytest.mark.eis("SEC-TOE-02")
def test_student_a_tegen_student_b(student_a, student_b):
    Token.maak(student_a, Token.Soort.HERSTELLEN, timedelta(hours=1))
    token = Token.objects.get(gebruiker=student_a)
    assert eigen_of_404(Token.objects.all(), student_a, pk=token.pk) == token
    with pytest.raises(Http404):
        eigen_of_404(Token.objects.all(), student_b, pk=token.pk)
    apparaat = BekendApparaat.objects.create(gebruiker=student_b, kenmerk_hash="b" * 64)
    gevonden = eigen_of_404(BekendApparaat.objects, student_b.email, veld="gebruiker__email")
    assert gevonden == apparaat
    with pytest.raises(Http404):
        eigen_of_404(BekendApparaat.objects, student_a.email, veld="gebruiker__email")
