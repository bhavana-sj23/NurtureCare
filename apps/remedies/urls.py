"""URL routes for the remedies app."""

from django.urls import path

from . import views

app_name = "remedies"

urlpatterns = [
    path("", views.remedy_list_view, name="list"),
    path("<int:remedy_id>/", views.remedy_detail_view, name="detail"),
]
