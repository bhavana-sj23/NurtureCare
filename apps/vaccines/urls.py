"""URL routes for the vaccines app."""

from django.urls import path

from . import views

app_name = "vaccines"

urlpatterns = [
    path("", views.vaccine_index_view, name="index"),
    path(
        "child/<int:child_id>/",
        views.child_schedule_view,
        name="child_schedule",
    ),
    path(
        "child/<int:child_id>/toggle/<int:vaccine_id>/",
        views.toggle_vaccine_given_view,
        name="toggle_given",
    ),
]
