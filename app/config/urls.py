from django.conf import settings
from django.urls import URLPattern, URLResolver, include, path

from accounts.views import (
    aanmelden,
    aanmelden_verstuurd,
    account,
    bevestig,
    bevestig_opnieuw,
    email_bevestig,
    inloggen,
    inloggen_code,
    tweestap,
    tweestap_uit,
    uitloggen,
    uitnodiging,
    wachtwoord_nieuw,
    wachtwoord_vergeten,
)
from feedback.views import feedback
from kern.beheer import beheer
from kern.views import (
    gezond,
    llms_txt,
    privacy,
    robots_txt,
    sitemap_xml,
    toegankelijkheid,
    voorbeeld,
    voorwaarden,
    welkom,
)
from leerpad.views import afronden, pad, station, vers
from oefenen.views import kaarten, oefenen, woordenlijst
from reciteren.views import reciteren

urlpatterns: list[URLPattern | URLResolver] = [
    path("", welkom, name="welkom"),
    path("privacy/", privacy, name="privacy"),
    path("voorwaarden/", voorwaarden, name="voorwaarden"),
    path("toegankelijkheid/", toegankelijkheid, name="toegankelijkheid"),
    path("gezond", gezond, name="gezond"),
    path("voorbeeld", voorbeeld, name="voorbeeld"),
    path("robots.txt", robots_txt, name="robots_txt"),
    path("llms.txt", llms_txt, name="llms_txt"),
    path("sitemap.xml", sitemap_xml, name="sitemap_xml"),
    path("aanmelden/", aanmelden, name="aanmelden"),
    path("aanmelden/verstuurd/", aanmelden_verstuurd, name="aanmelden_verstuurd"),
    path("bevestig/opnieuw/", bevestig_opnieuw, name="bevestig_opnieuw"),
    path("bevestig/<str:token>/", bevestig, name="bevestig"),
    path("wachtwoord/vergeten/", wachtwoord_vergeten, name="wachtwoord_vergeten"),
    path("wachtwoord/nieuw/<str:token>/", wachtwoord_nieuw, name="wachtwoord_nieuw"),
    path("uitnodiging/<str:token>/", uitnodiging, name="uitnodiging"),
    path("inloggen/", inloggen, name="inloggen"),
    path("inloggen/code/", inloggen_code, name="inloggen_code"),
    path("uitloggen/", uitloggen, name="uitloggen"),
    path("pad/", pad, name="pad"),
    path("pad/station/<int:nummer>/", station, name="station"),
    path("vers/<str:code>/", vers, name="vers"),
    path("vers/<str:code>/laag/<str:soort>/", vers, name="vers_laag"),
    path("vers/<str:code>/afgerond/", afronden, name="afronden"),
    path("oefenen/station/<int:nummer>/", oefenen, name="oefenen"),
    path("woordenlijst/", woordenlijst, name="woordenlijst"),
    path("woordenlijst/kaarten/", kaarten, name="kaarten"),
    path("reciteren/", reciteren, name="reciteren"),
    path("account/", account, name="account"),
    path("account/email/<str:token>/", email_bevestig, name="email_bevestig"),
    path("account/tweestap/", tweestap, name="tweestap"),
    path("account/tweestap/uit/", tweestap_uit, name="tweestap_uit"),
    path("", include("reflecties.urls")),
    path("", include("gids.urls")),
    path("", include("begeleiding.urls")),
    path("", include("privacy.urls")),
    path("feedback/", feedback, name="feedback"),
]

# SEC-TOE-04: het beheerscherm alleen op het geheime pad uit .env; zonder pad is er geen.
if settings.BEHEER_PAD:
    urlpatterns.append(path(f"{settings.BEHEER_PAD}/", beheer.urls))
