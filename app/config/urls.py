from django.urls import path

from kern.views import gezond

urlpatterns = [
    path("gezond", gezond, name="gezond"),
]
