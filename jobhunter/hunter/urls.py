from django.urls import path

from . import views

app_name = "hunter"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("profile/", views.profile, name="profile"),
    path("hunt/", views.new_hunt, name="new_hunt"),
    path("opportunity/<int:pk>/", views.opportunity, name="opportunity"),
    path("opportunity/<int:pk>/dossier/", views.build_dossier, name="build_dossier"),
    path("opportunity/<int:pk>/update/", views.update, name="update"),
]
