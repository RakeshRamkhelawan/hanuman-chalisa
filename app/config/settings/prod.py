"""Productie (hanumanchalisa.nl). Alle geheimen uit .env op de server (P08)."""

import os

from .base import *  # noqa: F403

DEBUG = False
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
ALLOWED_HOSTS = [h.strip() for h in os.environ["DJANGO_ALLOWED_HOSTS"].split(",")]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.environ["DJANGO_CSRF_TRUSTED_ORIGINS"].split(",")]

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

# WhiteNoise direct na SecurityMiddleware; alleen hier, want lokaal bestaat STATIC_ROOT niet.
MIDDLEWARE = [MIDDLEWARE[0], "whitenoise.middleware.WhiteNoiseMiddleware", *MIDDLEWARE[1:]]  # noqa: F405

# Alleen https achter Caddy (SEC-HDR-01, E7 §11); CSP, overige headers en cookies staan in base.py.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31_536_000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
# Alleen over https en voor precies dit domein (ASVS V3.3.1, #54).
SESSION_COOKIE_NAME = "__Host-sessionid"
CSRF_COOKIE_NAME = "__Host-csrftoken"
# Statische bestanden alleen voor de eigen site, geen CORS-header (ZAP, #54).
WHITENOISE_ALLOW_ALL_ORIGINS = False
# Geen HSTS-preload: dat is een blijvende aanmelding bij de browsers, en E7 vraagt het niet.
SILENCED_SYSTEM_CHECKS = ["security.W021"]
# Geen voorbeeldpagina op productie (ASVS V13.4.5, V15.2.3, #152). Test draait ook met deze
# instellingen en is te herkennen aan het extra wachtwoord (ADR 0030); daar blijft hij open.
VOORBEELD = bool(TESTOMGEVING_WACHTWOORD)  # noqa: F405
