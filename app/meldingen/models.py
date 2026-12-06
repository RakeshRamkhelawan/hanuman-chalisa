"""Mailwachtrij (E7 §7, FR-MAIL-04): een mail wordt eerst opgeslagen en daarna verstuurd door
`manage.py verstuur_mail`, zodat hij niet verloren gaat als Brevo even niet bereikbaar is."""

from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from kern.models import Tijdstempels


class Uitgaand(Tijdstempels):
    aan = models.EmailField(_("aan"))
    sjabloon = models.CharField(_("sjabloon"), max_length=40)
    onderwerp = models.CharField(_("onderwerp"), max_length=200)
    # Gewist na verzenden of opgeven: er kan een link met een geheime code in staan.
    tekst = models.TextField(_("tekst"))
    html = models.TextField(_("html"))
    pogingen = models.PositiveSmallIntegerField(_("pogingen"), default=0)
    volgende_poging = models.DateTimeField(_("volgende poging"), default=timezone.now)
    verstuurd_op = models.DateTimeField(_("verstuurd op"), null=True, blank=True)
    opgegeven_op = models.DateTimeField(_("opgegeven op"), null=True, blank=True)

    class Meta:
        verbose_name = _("uitgaande mail")
        verbose_name_plural = _("uitgaande mails")
        indexes = [models.Index(fields=["volgende_poging"], name="uitgaand_volgende_poging")]

    def __str__(self) -> str:
        return f"{self.sjabloon} #{self.pk}"
