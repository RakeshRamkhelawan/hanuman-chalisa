from django.urls import path

from reflecties.views import delen, opslaan, overzicht, verwijderen, wijzigen

urlpatterns = [
    path("vers/<str:code>/reflectie/", opslaan, name="reflectie_opslaan"),
    path("reflecties/", overzicht, name="reflecties"),
    path("reflecties/<uuid:kenmerk>/wijzigen/", wijzigen, name="reflectie_wijzigen"),
    path("reflecties/<uuid:kenmerk>/delen/", delen, name="reflectie_delen"),
    path("reflecties/<uuid:kenmerk>/verwijderen/", verwijderen, name="reflectie_verwijderen"),
]
