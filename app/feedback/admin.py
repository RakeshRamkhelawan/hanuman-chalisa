"""Feedback in het beheerscherm, tot het leraarsscherm er is (stap 9): alleen lezen."""

from django.contrib import admin

from feedback.models import Feedback
from kern.admin import AlleenLezen
from kern.beheer import beheer


@admin.register(Feedback, site=beheer)
class FeedbackAdmin(AlleenLezen, admin.ModelAdmin):
    list_display = ["aangemaakt", "gebruiker", "vers", "status"]
    list_filter = ["status"]
    fields = ["gebruiker", "vers", "tekst", "aangemaakt", "status", "notitie_leraar"]
