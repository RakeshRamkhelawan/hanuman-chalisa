from django.urls import path

from accounts.views import (
    aanmelden,
    aanmelden_verstuurd,
    bevestig,
    bevestig_opnieuw,
    inloggen,
    pad,
    uitloggen,
)
from kern.views import gezond, voorbeeld

urlpatterns = [
    path("gezond", gezond, name="gezond"),
    path("voorbeeld", voorbeeld, name="voorbeeld"),
    path("aanmelden/", aanmelden, name="aanmelden"),
    path("aanmelden/verstuurd/", aanmelden_verstuurd, name="aanmelden_verstuurd"),
    path("bevestig/opnieuw/", bevestig_opnieuw, name="bevestig_opnieuw"),
    path("bevestig/<str:token>/", bevestig, name="bevestig"),
    path("inloggen/", inloggen, name="inloggen"),
    path("uitloggen/", uitloggen, name="uitloggen"),
    path("pad/", pad, name="pad"),
]
