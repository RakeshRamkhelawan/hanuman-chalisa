"""Verstuurt de mails uit de wachtrij (E7 §7, FR-MAIL-04, NFR-BES-04). Elke minuut via de timer
`hanuman-mail@<omgeving>` (ADR 0033):

docker compose exec -T app python manage.py verstuur_mail

Mislukt een mail, dan volgt een nieuwe poging na 1, 5, 30 en 120 minuten; na 5 pogingen geeft de
taak hem op met een ERROR in het logboek, die de bewaking meldt. Na verzenden of opgeven wordt de
tekst gewist; na 30 dagen verdwijnt de hele regel. In het logboek nooit het adres (NFR-PRV-02).
"""

import logging
import smtplib
from datetime import timedelta

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from kern.taken import taak
from meldingen.models import Uitgaand

logger = logging.getLogger(__name__)
WACHTTIJD = [1, 5, 30, 120]  # minuten na poging 1 tot en met 4; poging 5 is de laatste
BEWAAR = timedelta(days=30)


class Command(BaseCommand):
    help = "Verstuurt de mails uit de wachtrij."

    def handle(self, *args: object, **opties: object) -> None:
        with taak("verstuur_mail") as uitkomst:
            nu = timezone.now()
            klaar = Uitgaand.objects.filter(verstuurd_op=None, opgegeven_op=None)
            # Plafond per uur (#153): een mailbom raakt de Brevo-rekening niet; de rest wacht.
            verstuurd = Uitgaand.objects.filter(verstuurd_op__gte=nu - timedelta(hours=1)).count()
            ruimte = max(0, min(100, settings.MAIL_PER_UUR - verstuurd))
            wachtend = klaar.filter(volgende_poging__lte=nu)
            ids = list(wachtend.values_list("pk", flat=True)[:ruimte])
            if len(ids) < min(100, wachtend.count()):
                logger.error("mailplafond van %s per uur bereikt", settings.MAIL_PER_UUR)
            # Per mail een eigen verbinding: is Brevo onbereikbaar, dan telt dat als poging.
            for pk in ids:
                with transaction.atomic():
                    # Draait er toch een tweede keer, dan slaat die deze mail over.
                    mail = klaar.select_for_update(skip_locked=True).filter(pk=pk).first()
                    if mail:
                        uitkomst[self._verstuur(mail)] += 1
            oud = Uitgaand.objects.filter(gewijzigd__lt=nu - BEWAAR)
            weg, _ = oud.exclude(verstuurd_op=None, opgegeven_op=None).delete()
            if weg:
                uitkomst["opgeruimd"] = weg

    def _verstuur(self, mail: Uitgaand) -> str:
        bericht = EmailMultiAlternatives(
            mail.onderwerp, mail.tekst, settings.DEFAULT_FROM_EMAIL, [mail.aan]
        )
        bericht.attach_alternative(mail.html, "text/html")
        mail.pogingen += 1
        try:
            bericht.send()
        except (smtplib.SMTPException, OSError) as fout:
            soort = type(fout).__name__
            if mail.pogingen < len(WACHTTIJD) + 1:
                mail.volgende_poging = timezone.now() + timedelta(
                    minutes=WACHTTIJD[mail.pogingen - 1]
                )
                mail.save()
                logger.warning(
                    "mail %s (%s) poging %s mislukt: %s",
                    mail.pk,
                    mail.sjabloon,
                    mail.pogingen,
                    soort,
                )
                return "later opnieuw"
            mail.opgegeven_op = timezone.now()
            self._wis(mail)
            logger.error(
                "mail %s (%s) opgegeven na %s pogingen: %s",
                mail.pk,
                mail.sjabloon,
                mail.pogingen,
                soort,
            )
            return "opgegeven"
        mail.verstuurd_op = timezone.now()
        self._wis(mail)
        return "verstuurd"

    @staticmethod
    def _wis(mail: Uitgaand) -> None:
        mail.tekst = mail.html = ""
        mail.save()
