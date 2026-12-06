"""Gedeelde reflecties in het beheerscherm, tot het leraarsscherm er is (stap 9). Alleen lezen,
en alleen wat gedeeld is: een niet-gedeelde reflectie bestaat hier niet, ook niet via het adres
of zoeken (SEC-TOE-03)."""

from django.contrib import admin
from django.db.models import QuerySet
from django.http import Http404, HttpRequest

from kern.admin import AlleenLezen
from kern.beheer import beheer
from reflecties.models import Reflectie


@admin.register(Reflectie, site=beheer)
class ReflectieAdmin(AlleenLezen, admin.ModelAdmin):
    list_display = ["aangemaakt", "gebruiker", "vers", "gedeeld_op"]
    fields = ["gebruiker", "vers", "tekst", "aangemaakt", "gewijzigd", "gedeeld_op"]
    search_fields = ["gebruiker__naam", "tekst"]

    def get_queryset(self, request: HttpRequest) -> QuerySet[Reflectie]:
        return (
            super().get_queryset(request).filter(gedeeld=True).select_related("gebruiker", "vers")
        )

    def get_object(
        self, request: HttpRequest, object_id: str, from_field: str | None = None
    ) -> Reflectie:
        # Django stuurt bij "bestaat niet" door met een melding; hier gewoon 404.
        gevonden = super().get_object(request, object_id, from_field)
        if gevonden is None:
            raise Http404
        return gevonden
