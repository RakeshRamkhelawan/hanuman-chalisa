"""Testaccounts en sessies voor de lokale ZAP-scan (deploy/zap/scan.sh); alleen in de scandatabase.

Draait via `manage.py shell` in de scancontainer en drukt per rol een sessiesleutel af.
"""

# pylint: disable=import-error  # draait in de app-container, waar de apps wel bestaan

import secrets
import time

from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY
from django.contrib.sessions.backends.db import SessionStore
from django.utils import timezone
from django_otp.plugins.otp_totp.models import TOTPDevice

from accounts.models import Gebruiker
from inhoud.models import Vers
from reflecties.models import Reflectie


def maak(email: str, naam: str, rol: str) -> Gebruiker:
    nu = timezone.now()
    gebruiker = Gebruiker.objects.filter(email=email).first() or Gebruiker.objects.create_user(
        email,
        secrets.token_urlsafe(24),
        naam=naam,
        leeftijd_bevestigd=True,
        toestemming_op=nu,
    )
    Gebruiker.objects.filter(pk=gebruiker.pk).update(rol=rol, email_bevestigd=nu)
    return Gebruiker.objects.get(pk=gebruiker.pk)


def sessie(gebruiker: Gebruiker) -> str:
    opslag = SessionStore()
    opslag.update(
        {
            SESSION_KEY: str(gebruiker.pk),
            BACKEND_SESSION_KEY: "django.contrib.auth.backends.ModelBackend",
            HASH_SESSION_KEY: gebruiker.get_session_auth_hash(),
            "ingelogd": time.time(),
            "actief": time.time(),
            "blijven": True,
        }
    )
    opslag.create()
    return str(opslag.session_key)


leraar = maak("leraar@voorbeeld.test", "Scan Leraar", "leraar")
student = maak("student@voorbeeld.test", "Scan Student", "student")
Gebruiker.objects.filter(pk=student.pk).update(begeleider=leraar)
TOTPDevice.objects.get_or_create(user=leraar, name="app", defaults={"confirmed": True})
vers = Vers.objects.order_by("volgorde").first()
if vers and not Reflectie.objects.filter(gebruiker=student).exists():
    Reflectie.objects.create(gebruiker=student, vers=vers, tekst="Testreflectie.", gedeeld=True)
print("student", sessie(student))  # noqa: T201
print("leraar", sessie(leraar))  # noqa: T201
