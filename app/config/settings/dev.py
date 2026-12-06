"""Ontwikkeling en tests op de eigen computer: alleen verzonnen waarden."""

import os

from .base import *  # noqa: F403
from .base import database_uit_url

DEBUG = True
SECRET_KEY = "alleen-voor-ontwikkeling-niet-geheim-0123456789-abcdefghijklmnop"  # noqa: S105 (verzonnen, alleen lokaal)
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]
DATABASES = {
    "default": database_uit_url(
        os.environ.get("DATABASE_URL", "postgres://hanuman:hanuman@127.0.0.1:5432/hanuman")
    )
}
# Mail lokaal naar de console; pytest vangt mail zelf op.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
