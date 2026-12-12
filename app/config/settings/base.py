"""Gedeelde instellingen (E7 §4). Geheimen en per-omgeving-waarden komen uit de omgeving."""

import os
from pathlib import Path
from urllib.parse import unquote, urlsplit

from csp.constants import NONE, SELF
from django.utils.translation import gettext_lazy as _

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def database_uit_url(url: str) -> dict:
    """Zet DATABASE_URL (postgres://gebruiker:wachtwoord@host:poort/naam) om naar instellingen."""
    delen = urlsplit(url)
    if delen.scheme not in ("postgres", "postgresql"):
        raise ValueError("DATABASE_URL moet met postgres:// beginnen")
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(delen.path.lstrip("/")),
        "USER": unquote(delen.username or ""),
        "PASSWORD": unquote(delen.password or ""),
        "HOST": delen.hostname or "",
        "PORT": str(delen.port or ""),
    }


# Admin en messages voor het beheerscherm (kern.beheer, SEC-TOE-04); `/admin/` bestaat niet.
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django_otp",
    "django_otp.plugins.otp_totp",
    "django_htmx",  # alleen voor htmx.js (zelf gehost) en {% htmx_script %}
    "accounts",
    "inhoud",
    "leerpad",
    "reflecties",
    "oefenen",
    "reciteren",
    "gids",
    "kennis",
    "begeleiding",
    "feedback",
    "privacy",
    "meldingen",
    "kern",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "kern.middleware.verzoek_logboek",
    "csp.middleware.CSPMiddleware",
    # Vooraan, zodat ook 401 en 429 van de middleware hieronder de header krijgen.
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "kern.middleware.permissions_policy",
    "kern.middleware.onderhoudsmodus",
    "kern.middleware.snelheidslimiet",
    "kern.middleware.testomgeving_wachtwoord",
    "kern.middleware.geen_nultekens",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    # Vóór CSRF: een view zonder regel geeft 404, ook bij een POST zonder token (SEC-TOE-01).
    "kern.middleware.Rechtencontrole",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "accounts.middleware.sessieduur",
    "accounts.middleware.apparaatcookie",
]

# Browserbeveiliging (SEC-HDR-02/03, E7 §11). Ook lokaal, zodat tests een inline script meteen zien.
CONTENT_SECURITY_POLICY = {
    "DIRECTIVES": {
        "default-src": [SELF],
        "script-src": [SELF],
        "style-src": [SELF],
        "img-src": [SELF],
        "font-src": [SELF],
        "connect-src": [SELF],
        "object-src": [NONE],
        "base-uri": [NONE],
        "form-action": [SELF],
        "frame-ancestors": [NONE],
    }
}
PERMISSIONS_POLICY = "camera=(), microphone=(), geolocation=()"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_HTTPONLY = True
# Sessies in de database (SEC-SES-01/05); hoe lang ze gelden beslist accounts.middleware.
SESSION_COOKIE_AGE = 14 * 24 * 3600
LOGIN_URL = "inloggen"
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
# Formulieren en HTMX sturen het token als veld mee; geen script leest het cookie (ZAP, #54).
CSRF_COOKIE_HTTPONLY = True

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "kern.context.donatie",
            ],
        },
    },
]

DATABASES = {"default": database_uit_url(os.environ.get("DATABASE_URL", "postgres://"))}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Eigen gebruikersmodel met e-mail als inlognaam (E7 §5); wachtwoorden met Argon2id (SEC-AUT-02).
AUTH_USER_MODEL = "accounts.Gebruiker"
PASSWORD_HASHERS = ["accounts.hashers.Argon2idHasher"]
# SEC-AUT-01: minstens 12 tekens, geen eisen aan tekensoorten, niet op een lijst van gelekte
# wachtwoorden (ASVS V6.2.12, #154): de 46.227 van 12 tekens of meer uit SecLists' top 1 miljoen
# (xato-net, MIT) en Django's eigen lijst. Django's lijst alleen had er daarvan 194.
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "accounts.wachtwoord.MinimaleLengte",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "accounts.wachtwoord.LeraarMinimaleLengte"},  # SEC-AUT-09: leraar 16 tekens
    {"NAME": "accounts.wachtwoord.Contextwoorden"},  # ASVS V6.2.11 (#152)
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
        "OPTIONS": {"password_list_path": BASE_DIR / "accounts" / "gelekte-wachtwoorden.txt.gz"},
    },
]
# Het beheerscherm (SEC-TOE-04) staat op dit pad; leeg = geen beheerscherm. Alleen in .env (P08).
BEHEER_PAD = os.environ.get("BEHEER_PAD", "").strip("/")
# Tweestapsverificatie (FR-ACC-08, ADR 0023). Foute codes remt accounts.afremmen af, net als foute
# wachtwoorden; de eigen afremming van django-otp staat daarom uit.
OTP_TOTP_ISSUER = "hanumanchalisa.nl"
OTP_TOTP_THROTTLE_FACTOR = 0
# Versie van de privacyverklaring en voorwaarden waarmee een student instemt (FR-ACC-02):
# de datum waarop Loes de teksten goedkeurde (#52). Nieuwe datum bij elke belangrijke wijziging.
PRIVACY_VERSIE = "2026-12-10"
# Volledige naam van de verwerkingsverantwoordelijke in de privacyverklaring; Loes zet hem in .env.
VERANTWOORDELIJKE = os.environ.get("VERANTWOORDELIJKE", "").strip() or "de beheerder"

# Gedeelde cache voor alle werkprocessen (snelheidslimiet, ADR 0029); tabel via createcachetable.
# Boven MAX_ENTRIES wist Django een derde van de regels, ook lopende tellingen van foute pogingen.
# De standaard (300) haalt een aanvaller met verzonnen adressen; 10.000 niet binnen de
# snelheidslimiet en de 15 minuten dat een telling blijft staan (#110).
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "cache",
        "OPTIONS": {"MAX_ENTRIES": 10_000},
    }
}
SNELHEIDSLIMIET_PER_MINUUT = 300
# Alleen van dit adres geloven we X-Forwarded-For (#153, H1): Caddy, met een vast adres op het eigen
# netwerk (compose.yml). Lokaal en in de tests is dat de testclient.
PROXY_ADRES = os.environ.get("PROXY_ADRES", "127.0.0.1")
# Plafond tegen een mailbom via de Brevo-rekening (#153, H1); daarboven wacht de rest een uur.
MAIL_PER_UUR = int(os.environ.get("MAIL_PER_UUR", "100"))
# Extra wachtwoord voor de testomgeving (ADR 0030); leeg = uit, zoals op productie.
TESTOMGEVING_WACHTWOORD = os.environ.get("TESTOMGEVING_WACHTWOORD", "")
# NFR-BES-05: "1" = elke pagina toont de onderhoudsmelding (P10); /gezond blijft werken.
ONDERHOUDSMODUS = os.environ.get("ONDERHOUDSMODUS", "0") == "1"

# E-mail via Brevo (E7 §7, P09); de login en sleutel staan alleen in .env (P08). Versturen gaat
# altijd via de wachtrij (meldingen.mail, manage.py verstuur_mail).
EMAIL_HOST = os.environ.get("EMAIL_HOST", "")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT") or 587)
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "1") == "1"
EMAIL_TIMEOUT = 30
CONTACT_EMAIL = os.environ.get("EMAIL_FROM") or "info@hanumanchalisa.nl"
DEFAULT_FROM_EMAIL = f"Hanuman Chalisa <{CONTACT_EMAIL}>"
# FR-OPN-03: link voor een vrijwillige donatie; leeg (of geen https://) = geen link (kern.context).
DONATIE_URL = os.environ.get("DONATIE_URL", "")

# Mistral (ADR 0016, 0027); de sleutel staat alleen in .env (P08). Het EU-endpoint wordt in stap 8
# vastgesteld; tot dan de standaard-API.
MISTRAL_API_KEY = os.environ.get("MISTRAL_API_KEY", "")
# Alleen het EU-endpoint belooft verwerking in de EU (#43).
MISTRAL_BASE_URL = os.environ.get("MISTRAL_BASE_URL") or "https://api.eu.mistral.ai/v1"
EMBED_MODEL = os.environ.get("EMBED_MODEL") or "mistral-embed"
# De gids (E7 §4/§8, P16): Mistral Small 4 en de startwaarden van de limieten.
MISTRAL_MODEL = os.environ.get("MISTRAL_MODEL") or "mistral-small-2603"
GIDS_TIMEOUT_SECONDEN = int(os.environ.get("GIDS_TIMEOUT_SECONDEN") or 30)
GIDS_MAX_VRAAG_TEKENS = int(os.environ.get("GIDS_MAX_VRAAG_TEKENS") or 1000)
GIDS_DAGLIMIET = int(os.environ.get("GIDS_DAGLIMIET") or 20)
GIDS_VERS_DAGLIMIET = int(os.environ.get("GIDS_VERS_DAGLIMIET") or 5)
GIDS_NIEUW_DAGLIMIET = int(os.environ.get("GIDS_NIEUW_DAGLIMIET") or 5)
GIDS_NIEUW_DAGEN = int(os.environ.get("GIDS_NIEUW_DAGEN") or 3)
GIDS_TOTAAL_DAGLIMIET = int(os.environ.get("GIDS_TOTAAL_DAGLIMIET") or 500)
# Dashboard (#171): geschatte kosten van de gids, in euro per miljoen tokens (vraag, antwoord).
# shortcut: prijslijst van Mistral voor Small 4 in december 2026, zonder moderatie en embeddings;
# bijwerken als de prijs of het model verandert.
GIDS_PRIJS_PER_MILJOEN = (0.12, 0.50)
KENNIS_TOP_N = int(os.environ.get("KENNIS_TOP_N") or 8)  # 8: ruimte naast 4 versblokken (#47)
MODERATIE_MODEL = os.environ.get("MODERATIE_MODEL") or "mistral-moderation-2603"
GIDS_SCHORS_NA = int(os.environ.get("GIDS_SCHORS_NA") or 3)  # geweigerde vragen binnen 24 uur
GIDS_SCHORS_UREN = int(os.environ.get("GIDS_SCHORS_UREN") or 24)
# Kennisbank (E7 §4): blokken van 600 tokens met 80 tokens overlap.
KENNIS_BLOK_TOKENS = int(os.environ.get("KENNIS_BLOK_TOKENS") or 600)
KENNIS_OVERLAP_TOKENS = int(os.environ.get("KENNIS_OVERLAP_TOKENS") or 80)

# Taal (ADR 0021): alle teksten via vertaalbestanden, nu alleen Nederlands.
LANGUAGE_CODE = "nl"
LANGUAGES = [("nl", _("Nederlands"))]
LOCALE_PATHS = [BASE_DIR / "locale"]
USE_I18N = True
TIME_ZONE = "Europe/Amsterdam"
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

# Eén regel JSON per gebeurtenis (E7 §9, kern/logboek.py), naar stdout zodat `docker logs` ook de
# fout achter een 500 toont; Django doet dat zelf alleen met DEBUG. De logger "django" krijgt geen
# eigen handlers (er zijn geen ADMINS), anders verschijnt lokaal alles twee keer.
# Op de server ook naar LOG_BESTAND; logrotate draait dat elke nacht, 90 dagen bewaard (SEC-LOG-03).
LOG_BESTAND = os.environ.get("LOG_BESTAND", "")
_BESTAND = {
    "class": "logging.handlers.WatchedFileHandler",
    "filename": LOG_BESTAND,
    "formatter": "json",
}
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"json": {"()": "kern.logboek.JsonOpmaak"}},
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "json"},
        **({"bestand": _BESTAND} if LOG_BESTAND else {}),
    },
    "root": {
        "handlers": ["console", *(["bestand"] if LOG_BESTAND else [])],
        "level": os.environ.get("LOG_LEVEL", "INFO"),
    },
    "loggers": {"django": {"handlers": []}},
}
# Voorbeeldpagina van het ontwerpsysteem (E8); op productie uit (ASVS V13.4.5, #152).
VOORBEELD = True
