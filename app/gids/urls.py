from django.urls import path

from gids.views import gids, intrekken

urlpatterns = [
    path("vers/<str:code>/gids/", gids, name="gids"),
    path("account/gids/", intrekken, name="gids_intrekken"),
]
