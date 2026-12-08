from django.urls import path

from begeleiding.views import (
    aanmeldingen,
    begeleider,
    blokkeren,
    feedback,
    feedback_wijzigen,
    kennis,
    notitie,
    overzicht,
    student,
)

urlpatterns = [
    path("leraar/", overzicht, name="leraar"),
    path("leraar/student/<uuid:kenmerk>/", student, name="leraar_student"),
    path("leraar/student/<uuid:kenmerk>/notitie/", notitie, name="leraar_notitie"),
    path("leraar/student/<uuid:kenmerk>/begeleider/", begeleider, name="leraar_begeleider"),
    path("leraar/student/<uuid:kenmerk>/blokkeren/", blokkeren, name="leraar_blokkeren"),
    path("leraar/feedback/", feedback, name="leraar_feedback"),
    path("leraar/feedback/<int:pk>/", feedback_wijzigen, name="leraar_feedback_wijzigen"),
    path("leraar/aanmeldingen/", aanmeldingen, name="leraar_aanmeldingen"),
    path("leraar/kennis/", kennis, name="leraar_kennis"),
]
