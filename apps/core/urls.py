"""URL routes for core pages (government schemes guide)."""

from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("schemes/", views.schemes_list_view, name="schemes"),
]
