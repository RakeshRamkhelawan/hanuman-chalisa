from django.urls import path

from accounts.views import inloggen, pad, uitloggen
from kern.views import gezond, voorbeeld

urlpatterns = [
    path("gezond", gezond, name="gezond"),
    path("voorbeeld", voorbeeld, name="voorbeeld"),
    path("inloggen/", inloggen, name="inloggen"),
    path("uitloggen/", uitloggen, name="uitloggen"),
    path("pad/", pad, name="pad"),
]
