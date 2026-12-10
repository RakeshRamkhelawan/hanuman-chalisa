from django.urls import path

from begeleiding.views import (
    aanmeldingen,
    afgerond,
    begeleider,
    berichten,
    blokkeren,
    feedback,
    feedback_wijzigen,
    kennis,
    notitie,
    opdracht,
    overzicht,
    reactie,
    student,
    uitloggen,
)

urlpatterns = [
    path("leraar/", overzicht, name="leraar"),
    path("leraar/student/<uuid:kenmerk>/", student, name="leraar_student"),
    path("leraar/student/<uuid:kenmerk>/notitie/", notitie, name="leraar_notitie"),
    path("leraar/student/<uuid:kenmerk>/opdracht/", opdracht, name="leraar_opdracht"),
    path("leraar/reflectie/<uuid:pk>/reactie/", reactie, name="leraar_reactie"),
    path("leraar/student/<uuid:kenmerk>/begeleider/", begeleider, name="leraar_begeleider"),
    path("leraar/student/<uuid:kenmerk>/blokkeren/", blokkeren, name="leraar_blokkeren"),
    path("leraar/student/<uuid:kenmerk>/uitloggen/", uitloggen, name="leraar_uitloggen"),
    path("leraar/uitloggen/", uitloggen, name="leraar_uitloggen_iedereen"),
    path("leraar/feedback/", feedback, name="leraar_feedback"),
    path("leraar/feedback/<int:pk>/", feedback_wijzigen, name="leraar_feedback_wijzigen"),
    path("leraar/aanmeldingen/", aanmeldingen, name="leraar_aanmeldingen"),
    path("leraar/kennis/", kennis, name="leraar_kennis"),
    path("berichten/", berichten, name="berichten"),
    path("berichten/<uuid:pk>/afgerond/", afgerond, name="opdracht_afgerond"),
]
