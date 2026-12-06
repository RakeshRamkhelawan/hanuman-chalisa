"""Het beheerscherm (E7: `/<BEHEER_PAD>/`, SEC-TOE-04). Een eigen site in plaats van `admin.site`:
#27 hangt hem aan `BEHEER_PAD`, met inloggen en wachtwoordbevestiging na 30 minuten."""

from django.contrib.admin import AdminSite
from django.utils.translation import gettext_lazy as _


class Beheer(AdminSite):
    site_header = _("Beheer hanumanchalisa.nl")
    site_title = _("Beheer")
    index_title = _("Inhoud en gebruikers")


beheer = Beheer(name="beheer")
