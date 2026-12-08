"""Ruimt gebruikte en verlopen links, verlopen sessies, verlopen cacheregels en regels uit het
beveiligingslog ouder dan 90 dagen op (E7, SEC-AUT-06, SEC-SES-05, SEC-LOG-03). Elke nacht om
02:00 via de timer `hanuman-opruimen@<omgeving>`:

docker compose exec -T app python manage.py ruim_tokens_op
"""

from datetime import timedelta

from django.conf import settings
from django.contrib.sessions.models import Session
from django.core.management.base import BaseCommand
from django.db import connection
from django.db.models import Q
from django.utils import timezone

from accounts.models import Token
from kern.models import Beveiligingslog
from kern.taken import taak


class Command(BaseCommand):
    help = "Verwijdert oude links, verlopen sessies en beveiligingslog ouder dan 90 dagen."

    def handle(self, *args: object, **opties: object) -> None:
        with taak("ruim_tokens_op") as uitkomst:
            nu = timezone.now()
            oud = Q(gebruikt_op__isnull=False) | Q(verloopt_op__lt=nu)
            links, _ = Token.objects.filter(oud).delete()
            # Wat clearsessions doet, maar met een telling voor het logboek.
            sessies, _ = Session.objects.filter(expire_date__lt=nu).delete()
            grens = nu - timedelta(days=90)
            beveiligingslog, _ = Beveiligingslog.objects.filter(aangemaakt__lt=grens).delete()
            # DatabaseCache ruimt verlopen regels pas op boven MAX_ENTRIES (review #55).
            with connection.cursor() as c:
                tabel = connection.ops.quote_name(str(settings.CACHES["default"]["LOCATION"]))
                c.execute(f"DELETE FROM {tabel} WHERE expires < %s", [nu])  # noqa: S608  # nosec B608: vaste tabelnaam
                cache = c.rowcount
            if links:
                uitkomst["links"] = links
            if sessies:
                uitkomst["sessies"] = sessies
            if beveiligingslog:
                uitkomst["beveiligingslog"] = beveiligingslog
            if cache:
                uitkomst["cache"] = cache
