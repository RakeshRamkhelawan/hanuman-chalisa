"""Het beveiligingslog in het beheerscherm (E7 §9, SEC-LOG-01): de leraar kan het alleen lezen."""

from django.contrib import admin
from django.http import HttpRequest

from kern.beheer import beheer
from kern.models import Beveiligingslog


@admin.register(Beveiligingslog, site=beheer)
class BeveiligingslogAdmin(admin.ModelAdmin):
    list_display = ["aangemaakt", "gebeurtenis", "gebruiker_id", "ip", "extra"]
    list_filter = ["gebeurtenis"]

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False
