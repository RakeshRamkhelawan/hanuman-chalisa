from django.urls import path

from begeleiding.views import begeleider, notitie, overzicht, student

urlpatterns = [
    path("leraar/", overzicht, name="leraar"),
    path("leraar/student/<uuid:kenmerk>/", student, name="leraar_student"),
    path("leraar/student/<uuid:kenmerk>/notitie/", notitie, name="leraar_notitie"),
    path("leraar/student/<uuid:kenmerk>/begeleider/", begeleider, name="leraar_begeleider"),
]
