"""Beheerscherm voor de leerinhoud (FR-INH-02, P15). Het scherm gaat open in #27, op `BEHEER_PAD`.

Verzen en lagen staan vast (43 × 6): die kan Loes bewerken, niet toevoegen of verwijderen.
Woorden en oefenvragen mag ze ook toevoegen en verwijderen; de export schrijft dat terug.
"""

from django import forms
from django.contrib import admin
from django.http import HttpRequest
from django.utils.translation import gettext_lazy as _

from inhoud.models import Laag, Oefenvraag, Vers, Woord
from kern.beheer import beheer


class AlleenBewerken:
    def has_add_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False


class LaagInline(AlleenBewerken, admin.StackedInline):
    model = Laag
    fields = ["soort", "tekst", "bronnen"]
    readonly_fields = ["soort"]
    ordering = ["id"]  # de volgorde van de import: klank … stilte


@admin.register(Vers, site=beheer)
class VersAdmin(AlleenBewerken, admin.ModelAdmin):
    list_display = ["code", "station", "vertaling"]
    list_filter = ["station"]
    search_fields = ["code", "transliteratie", "vertaling"]
    readonly_fields = ["code", "volgorde", "station"]
    fields = ["code", "volgorde", "station", "devanagari", "transliteratie", "vertaling"]
    inlines = [LaagInline]


@admin.register(Woord, site=beheer)
class WoordAdmin(admin.ModelAdmin):
    list_display = ["woord", "betekenis"]
    search_fields = ["woord", "betekenis"]
    fields = ["woord", "betekenis", "verzen"]


class OefenvraagFormulier(forms.ModelForm):
    """Opties als regels en het juiste antwoord vanaf 1, in plaats van een lijst en een index."""

    opties = forms.CharField(
        label=_("opties"),
        widget=forms.Textarea(attrs={"rows": 5}),
        help_text=_("Eén optie per regel, 3 tot 5 opties."),
    )
    juist = forms.IntegerField(
        label=_("juiste optie"),
        min_value=1,
        help_text=_("Het nummer van de juiste optie; de bovenste optie is 1."),
    )

    class Meta:
        model = Oefenvraag
        fields = ["station", "nummer", "vraag", "opties", "juist", "uitleg"]

    def __init__(self, *args: object, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)  # type: ignore[arg-type]
        if self.instance.pk:
            self.initial["opties"] = "\n".join(self.instance.opties)
            self.initial["juist"] = self.instance.juist + 1

    def clean_opties(self) -> list[str]:
        return [r.strip() for r in self.cleaned_data["opties"].splitlines() if r.strip()]

    def clean_juist(self) -> int:
        return self.cleaned_data["juist"] - 1


@admin.register(Oefenvraag, site=beheer)
class OefenvraagAdmin(admin.ModelAdmin):
    form = OefenvraagFormulier
    list_display = ["station", "nummer", "vraag"]
    list_display_links = ["vraag"]
    list_filter = ["station"]
    search_fields = ["vraag", "uitleg"]
