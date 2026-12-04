from django.urls import path

from kern.views import gezond, voorbeeld

urlpatterns = [
    path("gezond", gezond, name="gezond"),
    path("voorbeeld", voorbeeld, name="voorbeeld"),
]
