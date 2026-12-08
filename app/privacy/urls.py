from django.urls import path

from privacy.views import downloaden, overzicht, verwijderen

urlpatterns = [
    path("account/gegevens/", overzicht, name="gegevens"),
    path("account/gegevens/downloaden/", downloaden, name="gegevens_downloaden"),
    path("account/verwijderen/", verwijderen, name="account_verwijderen"),
]
