"""Lijst van verwijderde accounts (E7 §5, FR-PRV-05, P11): alleen het interne kenmerk en de datum,
geen persoonsgegevens. Na het terugzetten van een back-up verwijdert `verwijder_opnieuw` deze
accounts opnieuw."""

from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Verwijderd(models.Model):
    kenmerk = models.UUIDField(_("intern kenmerk"), unique=True)
    verwijderd_op = models.DateTimeField(_("verwijderd op"), default=timezone.now)

    class Meta:
        verbose_name = _("verwijderd account")
        verbose_name_plural = _("verwijderde accounts")
        ordering = ["-verwijderd_op"]

    def __str__(self) -> str:
        return f"{self.verwijderd_op:%Y-%m-%d}"
