"""Alleen voor de lokale ZAP-scan (P03, deploy/zap/scan.sh): productie zonder https en zonder
snelheidslimiet, zodat ZAP de app over http kan aanvallen. Https en cookies: op test."""

from .prod import *  # noqa: F403

SECURE_PROXY_SSL_HEADER = None
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SESSION_COOKIE_NAME = "sessionid"  # __Host- vraagt https
CSRF_COOKIE_NAME = "csrftoken"
SECURE_HSTS_SECONDS = 0
SNELHEIDSLIMIET_PER_MINUUT = 100_000
