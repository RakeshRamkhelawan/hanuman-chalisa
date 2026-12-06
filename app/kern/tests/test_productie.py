"""Gedrag dat alleen met de productie-instellingen opvalt; lokaal gaat het anders goed."""

import logging

import pytest
from django.core.management import call_command

PRODUCTIEOPSLAG = "whitenoise.storage.CompressedManifestStaticFilesStorage"


@pytest.mark.django_db
def test_elke_static_verwijzing_staat_in_het_manifest(client, settings, tmp_path):
    """In productie geeft een onbekend static-bestand een 500 voor de hele pagina."""
    settings.STATIC_ROOT = tmp_path
    settings.STORAGES = {**settings.STORAGES, "staticfiles": {"BACKEND": PRODUCTIEOPSLAG}}
    call_command("collectstatic", "--noinput", verbosity=0)
    assert client.get("/voorbeeld").status_code == 200


def test_fouten_komen_ook_zonder_debug_in_het_logboek():
    """Django zelf schrijft een 500 alleen met DEBUG weg; zonder dit blijft docker logs leeg."""
    root = logging.getLogger()
    assert any(
        type(h) is logging.StreamHandler  # pylint: disable=unidiomatic-typecheck
        and not h.filters
        for h in root.handlers
    )
    django = logging.getLogger("django")
    assert django.propagate
    assert django.handlers == []
