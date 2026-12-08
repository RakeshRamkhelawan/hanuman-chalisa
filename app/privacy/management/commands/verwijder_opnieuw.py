"""Na het terugzetten van een back-up (P11, FR-PRV-05): verwijdert opnieuw elk account waarvan het
kenmerk op de lijst van verwijderde accounts staat.

docker compose exec -T app python manage.py verwijder_opnieuw
"""

from django.core.management.base import BaseCommand

from accounts.models import Gebruiker
from kern.taken import taak
from privacy.gegevens import verwijder
from privacy.models import Verwijderd


class Command(BaseCommand):
    help = "Verwijdert accounts opnieuw die na een back-upherstel terug zijn gekomen."

    def handle(self, *args: object, **opties: object) -> None:
        with taak("verwijder_opnieuw") as uitkomst:
            kenmerken = Verwijderd.objects.values("kenmerk")
            for gebruiker in Gebruiker.objects.filter(kenmerk__in=kenmerken):
                verwijder(gebruiker, reden="opnieuw")
                uitkomst["verwijderd"] += 1
            self.stdout.write(f"{uitkomst['verwijderd']} account(s) opnieuw verwijderd.")
