"""Ruimt gebruikte en verlopen links en verlopen sessies op (E7, SEC-AUT-06, SEC-SES-05). Elke
nacht om 02:00 via de timer `hanuman-opruimen@<omgeving>`:

docker compose exec -T app python manage.py ruim_tokens_op
"""

from django.contrib.sessions.models import Session
from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone

from accounts.models import Token
from kern.taken import taak


class Command(BaseCommand):
    help = "Verwijdert gebruikte en verlopen links en verlopen sessies."

    def handle(self, *args: object, **opties: object) -> None:
        with taak("ruim_tokens_op") as uitkomst:
            nu = timezone.now()
            oud = Q(gebruikt_op__isnull=False) | Q(verloopt_op__lt=nu)
            links, _ = Token.objects.filter(oud).delete()
            # Wat clearsessions doet, maar met een telling voor het logboek.
            sessies, _ = Session.objects.filter(expire_date__lt=nu).delete()
            if links:
                uitkomst["links"] = links
            if sessies:
                uitkomst["sessies"] = sessies
