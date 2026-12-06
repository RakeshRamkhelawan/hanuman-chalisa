"""Het beveiligingslog in het beheerscherm (E7 §9, SEC-LOG-01): de leraar kan het alleen lezen.
AlleenLezen gebruiken ook reflecties en feedback."""

from django.contrib import admin
from django.http import HttpRequest

from kern.beheer import beheer
from kern.models import Beveiligingslog


class AlleenLezen:
    """In het beheerscherm alleen bekijken: niet toevoegen, wijzigen of verwijderen. Zonder
    wijzigrecht toont Django alle velden alleen-lezen."""

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False


@admin.register(Beveiligingslog, site=beheer)
class BeveiligingslogAdmin(AlleenLezen, admin.ModelAdmin):
    list_display = ["aangemaakt", "gebeurtenis", "gebruiker_id", "ip", "extra"]
    list_filter = ["gebeurtenis"]
