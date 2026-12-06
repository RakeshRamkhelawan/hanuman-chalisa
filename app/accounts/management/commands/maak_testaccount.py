"""Een bevestigd testaccount op de testomgeving, zolang aanmelden er nog niet is (#22). Het
wachtwoord typ je zelf, onzichtbaar; het komt nergens anders dan als hash in de database.

docker compose exec app python manage.py maak_testaccount <e-mail> <naam>
"""

import getpass
import os

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.utils import timezone

from accounts.models import Gebruiker


class Command(BaseCommand):
    help = "Maakt een bevestigd testaccount (niet op productie)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("email")
        parser.add_argument("naam")

    def handle(self, *args: object, email: str, naam: str, **opties: object) -> None:
        if os.environ.get("OMGEVING") == "prod":
            raise CommandError("Testaccounts horen niet op productie.")
        if Gebruiker.objects.filter(email=email.lower()).exists():
            raise CommandError(f"Er is al een account met dit e-mailadres: {email}")
        wachtwoord = getpass.getpass("Wachtwoord (min. 12 tekens): ")
        if len(wachtwoord) < 12:
            raise CommandError("Te kort: minstens 12 tekens (SEC-AUT-01).")
        nu = timezone.now()
        Gebruiker.objects.create_user(
            email=email,
            wachtwoord=wachtwoord,
            naam=naam,
            herkomst=Gebruiker.Herkomst.ANDERS,
            leeftijd_bevestigd=True,
            toestemming_op=nu,
            toestemming_versie="testaccount",
            email_bevestigd=nu,
        )
        self.stdout.write(f"Testaccount {email.lower()} gemaakt en bevestigd.")
