"""De enige manier om een rol te wijzigen (FR-ACC-10): alleen op de server.

docker compose exec -T app python manage.py zet_rol <e-mail> leraar
"""

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.utils import timezone

from accounts.models import Gebruiker
from kern.beveiliging import Soort, log


class Command(BaseCommand):
    help = "Zet de rol van een gebruiker (student, leraar of beheerder)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("email")
        parser.add_argument("rol", choices=Gebruiker.Rol.values)

    def handle(self, *args: object, email: str, rol: str, **opties: object) -> None:
        gebruiker = Gebruiker.objects.filter(email=email.lower()).first()
        if not gebruiker:
            raise CommandError(f"Geen gebruiker met dit e-mailadres: {email}")
        Gebruiker.objects.filter(pk=gebruiker.pk).update(rol=rol, gewijzigd=timezone.now())
        log(Soort.ROL_GEWIJZIGD, gebruiker, van=gebruiker.rol, naar=rol)
        self.stdout.write(f"Rol van {email.lower()} is nu {rol}.")
        if rol != Gebruiker.Rol.STUDENT:
            # De lengte is aan de hash niet te zien; het nieuwe wachtwoord toetst wel op 16.
            self.stdout.write(
                self.style.WARNING(
                    "Let op: een leraar heeft een wachtwoord van minstens 16 tekens nodig "
                    "(SEC-AUT-09). Is het huidige korter, kies dan een nieuw via "
                    "/wachtwoord/vergeten/."
                )
            )
