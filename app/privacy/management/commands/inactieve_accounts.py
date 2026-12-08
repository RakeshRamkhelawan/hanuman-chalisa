"""Inactieve studentaccounts (FR-PRV-03): na 12 maanden zonder inloggen een mail, na nog een
maand zonder inloggen verwijderd. Leraars en de beheerder blijven buiten schot. Elke nacht om
02:30 via de timer `hanuman-inactief@<omgeving>`:

docker compose exec -T app python manage.py inactieve_accounts
"""

from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db.models import F
from django.db.models.functions import Coalesce
from django.urls import reverse
from django.utils import timezone

from accounts.models import Gebruiker
from kern.taken import taak
from meldingen.mail import zet_klaar
from privacy.gegevens import verwijder

JAAR = timedelta(days=365)
MAAND = timedelta(days=30)


class Command(BaseCommand):
    help = "Waarschuwt en verwijdert studentaccounts die lang niet zijn gebruikt."

    def handle(self, *args: object, **opties: object) -> None:
        with taak("inactieve_accounts") as uitkomst:
            nu = timezone.now()
            studenten = Gebruiker.objects.filter(rol=Gebruiker.Rol.STUDENT).annotate(
                actief=Coalesce("last_login", "aangemaakt")
            )
            # Wie na de waarschuwing weer inlogde, begint opnieuw.
            terug = studenten.filter(inactief_gewaarschuwd_op__lt=F("actief")).update(
                inactief_gewaarschuwd_op=None
            )
            if terug:
                uitkomst["terug"] = terug
            for student in studenten.filter(
                inactief_gewaarschuwd_op__lt=nu - MAAND, actief__lt=nu - JAAR
            ):
                verwijder(student, reden="inactief")
                uitkomst["verwijderd"] += 1
            site = (settings.CSRF_TRUSTED_ORIGINS or ["http://localhost:8000"])[0]
            tot = (nu + MAAND).strftime("%d-%m-%Y")
            for student in studenten.filter(
                inactief_gewaarschuwd_op__isnull=True, actief__lt=nu - JAAR
            ):
                zet_klaar(
                    student.email,
                    "inactief_waarschuwing",
                    naam=student.naam,
                    link=site + reverse("inloggen"),
                    tot=tot,
                )
                student.inactief_gewaarschuwd_op = nu
                student.save(update_fields=["inactief_gewaarschuwd_op"])
                uitkomst["gewaarschuwd"] += 1
